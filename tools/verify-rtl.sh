#!/usr/bin/env bash
set -euo pipefail
mkdir -p build
simulate() {
    local top=$1
    shift
    iverilog -g2012 -s "$top" -o "build/$top" "$@" "tests/$top.sv"
    timeout 90 vvp "build/$top"
}
case "$1" in
    snes) simulate snes_ram_tb cores/snes/ppuoam.v cores/snes/ppucgram.v ;;
    gba) bash host/test_gba_memory.sh ;;
    gbc) simulate gbc_cartridge_tb cores/gbc/cartridge.sv ;;
    megadrive)
        verilator --binary --timing -Wno-fatal -j 3 --top-module console_ddr_video_tb --Mdir build/ddr-test cores/console_ddr_video.sv tests/console_ddr_video_tb.sv
        timeout 120 build/ddr-test/Vconsole_ddr_video_tb | tee build/ddr-test.log
        grep -q PASS_CONSOLE_DDR_VIDEO_AND_QUIESCE build/ddr-test.log ;;
    nes) simulate nes_hdmi_pcm_tb cores/nes_hdmi_pcm.sv ;;
    cps1) simulate cps_bank_axi_tb rtl/cps_bank_axi.sv ;;
    cps15) bash tests/run_cps_qsound_clock.sh ;;
    cps2) simulate cps2_object_ram_tb rtl/cps2_object_ram.sv ;;
    neogeo) simulate neogeo_axi_merge3_tb rtl/neogeo/axi_merge3.sv ;;
    *) exit 2 ;;
esac
