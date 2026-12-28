// EDM pulse controller for the control board (control/), Raspberry Pi Pico (RP2040, not Pico 2).
// Board package: Arduino Mbed OS RP2040 Boards, board "Raspberry Pi Pico" (arduino:mbed_rp2040:pico).
// NOT YET RUN ON HARDWARE. Do the bench checks in README.md before connecting any power supply.
//
// The PIO state machine makes the pulses. If this code stops, the pulses already queued (2 at most) finish and then
// everything goes off. The watchdog then resets the chip, which disconnects the outputs until the operator resets.
// Do not call Serial1.begin(): its default pins are channels 1 and 2.
#include "hardware/pio.h"
#include "hardware/adc.h"
#include "hardware/dma.h"
#include "hardware/uart.h"
#include "hardware/pwm.h"
#include "hardware/clocks.h"
#include "hardware/watchdog.h"
#include "hardware/sync.h"
#include <platform/FileHandle.h>
#include <platform/mbed_error.h>
#include "edm_pulse.pio.h"
#include "edm_logic.h"

enum {
  P_OFF1 = 0, P_IGN = 8, P_HOLD = 9, P_ISET = 10, P_ARM_N = 11, P_TX = 12, P_RX = 13, P_FEED_OK = 14, P_SPARK_EN = 15,
  P_SR_DATA = 16, P_SR_LOAD = 17, P_SR_CLK = 18, P_GAP_LOW = 19, P_TRIP = 20, P_RESET_N = 21, P_STATUS = 22, P_VGAP = 26
};
static const uint32_t PULSE_PINS = 0x3FF, PULSE_REST = 0x2FF;   // GPIO0-7 high = channels off, 8 low = no ignition, 9 high = hold
static const uint32_t WATCHDOG_MS = 50, PWM_TOP = 1249;         // 125 MHz / 1250 = 100 kHz

static PIO const PULSE = pio0, STATUS = pio1;
static uint pulseAt, statusAt;
static int dmaCh;
static uint16_t ring[256] __attribute__((aligned(512)));       // GPIO26, 27, 28, 29 in turn
static uint32_t ringAt, sum[4], cnt;
static Edm edm;
static EdmOut out;
static bool armed;

// If Mbed OS crashes it prints a report, by default on GPIO0 and GPIO1: here those switch channels 1 and 2.
// So disconnect the outputs on a crash, and throw the text away.
static void disconnectOutputs() { gpio_put(P_ARM_N, true); gpio_set_dir(P_ARM_N, GPIO_OUT); }
extern "C" void mbed_error_hook(const mbed_error_ctx *) { disconnectOutputs(); }
class NoConsole : public mbed::FileHandle {
  ssize_t read(void *, size_t) override { return 0; }
  ssize_t write(const void *, size_t n) override { return n; }
  off_t seek(off_t, int) override { return -1; }
  int close() override { return 0; }
};
static NoConsole noConsole;
REDIRECT_STDOUT_TO(&noConsole)

static void outPin(uint p, bool v) { _gpio_init(p); gpio_put(p, v); gpio_set_dir(p, GPIO_OUT); }

static void pulseReset() {                                     // stop at once and go back to waiting for a pulse
  pio_sm_set_enabled(PULSE, 0, false);
  pio_sm_set_pins_with_mask(PULSE, 0, PULSE_REST, PULSE_PINS);
  pio_sm_clear_fifos(PULSE, 0);
  pio_sm_restart(PULSE, 0);
  pio_sm_exec(PULSE, 0, pio_encode_jmp(pulseAt) | pio_encode_sideset(2, 2));
  pio_sm_set_enabled(PULSE, 0, true);
}

static void adcStart() {
  adc_run(false);
  dma_channel_abort(dmaCh);
  adc_fifo_drain();
  adc_select_input(0);
  adc_set_round_robin(0x0F);
  dma_channel_config c = dma_channel_get_default_config(dmaCh);
  channel_config_set_transfer_data_size(&c, DMA_SIZE_16);
  channel_config_set_read_increment(&c, false);
  channel_config_set_write_increment(&c, true);
  channel_config_set_ring(&c, true, 9);
  channel_config_set_dreq(&c, DREQ_ADC);
  dma_channel_configure(dmaCh, &c, ring, &adc_hw->fifo, 0xFFFFFFFC, true);   // about 12 hours, then restarted below
  ringAt = 0; cnt = 0; for (int i = 0; i < 4; i++) sum[i] = 0;
  adc_run(true);
}

static bool adcPoll(EdmIn &in) {
  if (dma_hw->ch[dmaCh].transfer_count < 100000) { adcStart(); return false; }
  uint32_t head = ((dma_hw->ch[dmaCh].write_addr - (uint32_t)ring) / 2) & 0xFC;    // whole groups of four only
  for (int k = 0; k < 8 && ringAt != head; k++) {
    for (int i = 0; i < 4; i++) sum[i] += ring[ringAt + i];
    ringAt = (ringAt + 4) & 0xFF; cnt++;
  }
  if (cnt < 500) return false;                                 // 20 ms
  int32_t mv[4]; for (int i = 0; i < 4; i++) { mv[i] = (int32_t)((uint64_t)sum[i] * 3300 / 4096 / cnt); sum[i] = 0; }
  cnt = 0; in.vgapMv = mv[0]; in.igapMv = mv[1]; in.tempMv = mv[2]; in.vsysMv = mv[3] * 3;
  return true;
}

void setup() {
  outPin(P_ARM_N, true);                                       // first of all: outputs disconnected
  outPin(P_FEED_OK, false);
  outPin(P_STATUS, false);
  _gpio_init(P_RESET_N);                                        // input: never driven high
  _gpio_init(P_SPARK_EN); gpio_pull_down(P_SPARK_EN);
  _gpio_init(P_TRIP); gpio_pull_up(P_TRIP);                     // a broken wire reads as tripped
  _gpio_init(P_GAP_LOW); gpio_pull_down(P_GAP_LOW);
  bool wd = watchdog_enable_caused_reboot(), clockOk = clock_get_hz(clk_sys) == 125000000;

  // pulse engine
  pulseAt = pio_add_program(PULSE, &edm_pulse_program);
  pio_sm_config c = edm_pulse_program_get_default_config(pulseAt);
  sm_config_set_out_pins(&c, P_OFF1, 8);
  sm_config_set_sideset_pins(&c, P_IGN);
  sm_config_set_jmp_pin(&c, P_GAP_LOW);
  sm_config_set_out_shift(&c, true, false, 32);
  sm_config_set_clkdiv(&c, 1.0f);
  pio_sm_init(PULSE, 0, pulseAt, &c);
  pio_sm_set_pins_with_mask(PULSE, 0, PULSE_REST, PULSE_PINS);
  pio_sm_set_pindirs_with_mask(PULSE, 0, PULSE_PINS, PULSE_PINS);
  for (uint p = P_OFF1; p <= P_HOLD; p++) pio_gpio_init(PULSE, p);
  pulseReset();

  // status inputs
  statusAt = pio_add_program(STATUS, &edm_status_program);
  c = edm_status_program_get_default_config(statusAt);
  sm_config_set_in_pins(&c, P_SR_DATA);
  sm_config_set_sideset_pins(&c, P_SR_LOAD);
  sm_config_set_in_shift(&c, false, false, 32);
  sm_config_set_clkdiv(&c, 12.5f);
  pio_sm_init(STATUS, 0, statusAt, &c);
  pio_sm_set_pindirs_with_mask(STATUS, 0, 3u << P_SR_LOAD, 7u << P_SR_DATA);
  pio_gpio_init(STATUS, P_SR_DATA); pio_gpio_init(STATUS, P_SR_LOAD); pio_gpio_init(STATUS, P_SR_CLK);
  pio_sm_set_enabled(STATUS, 0, true);

  // current setting
  gpio_set_function(P_ISET, GPIO_FUNC_PWM);
  uint s = pwm_gpio_to_slice_num(P_ISET);
  pwm_set_wrap(s, PWM_TOP); pwm_set_gpio_level(P_ISET, 0); pwm_set_enabled(s, true);

  // analogue inputs, 100,000 samples a second shared by four
  adc_init();
  for (uint p = P_VGAP; p < P_VGAP + 4; p++) adc_gpio_init(p);
  adc_fifo_setup(true, true, 1, false, false);
  adc_set_clkdiv(479);
  dmaCh = dma_claim_unused_channel(true);
  adcStart();

  // link to the Arduino
  uart_init(uart0, 115200);
  gpio_set_function(P_TX, GPIO_FUNC_UART); gpio_set_function(P_RX, GPIO_FUNC_UART); gpio_pull_up(P_RX);

  edmInit(edm, time_us_32(), !clockOk ? F_CLOCK : wd ? F_WATCHDOG : F_POWER_UP);
  watchdog_enable(WATCHDOG_MS, false);
}

void loop() {
  EdmIn in = EdmIn();
  in.sparkEn = gpio_get(P_SPARK_EN);
  in.trip = gpio_get(P_TRIP);
  uint32_t anyShort = 0;
  for (int k = 0; k < 8 && !pio_sm_is_rx_fifo_empty(STATUS, 0); k++) { in.sr = pio_sm_get(STATUS, 0); anyShort |= in.sr & SR_SHORT; in.srNew = 1; }
  in.sr |= anyShort;
  in.adcNew = adcPoll(in);
  for (int k = 0; k < 4 && uart_is_readable(uart0); k++) edmRxByte(edm, uart_getc(uart0), time_us_32());

  in.now = time_us_32();
  edmTick(edm, in, out);

  if (!out.arm && armed) { gpio_put(P_ARM_N, true); pulseReset(); armed = false; }        // disconnect first, then stop
  else if (out.arm && !armed) { pulseReset(); gpio_put(P_ARM_N, false); armed = true; }
  gpio_put(P_FEED_OK, out.feedOk);
  gpio_set_dir(P_RESET_N, out.resetLow ? GPIO_OUT : GPIO_IN);                              // its output value is always 0
  gpio_put(P_STATUS, out.led);
  pwm_set_gpio_level(P_ISET, out.isetPermille * (PWM_TOP + 1) / 1000);

  if (armed) {
    for (int k = 0; k < 4 && !pio_sm_is_rx_fifo_empty(PULSE, 0); k++) { uint32_t r = pio_sm_get(PULSE, 0); edmResult(edm, time_us_32(), r); }
    uint32_t w[2];
    if (edmNextPulse(edm, time_us_32(), w)) {
      uint32_t irq = save_and_disable_interrupts();                                        // both words together
      pio_sm_put(PULSE, 0, w[0]); pio_sm_put(PULSE, 0, w[1]);
      restore_interrupts(irq);
    }
  }
  while (uart_is_writable(uart0)) { int ch = edmTxByte(edm); if (ch < 0) break; uart_get_hw(uart0)->dr = (uint32_t)ch; }
  watchdog_update();
}
