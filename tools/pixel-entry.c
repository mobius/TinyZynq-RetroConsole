/* Linux ARM EABI. Standalone exit code only. No device or file access. */
extern int psx_pixel_selftest(void);
int puts(const char *unused) { (void)unused; return 0; }
__attribute__((noreturn)) void _start(void) {
    register int result __asm__("r0") = psx_pixel_selftest();
    register int exit_nr __asm__("r7") = 1;
    __asm__ volatile ("svc 0" :: "r"(result), "r"(exit_nr) : "memory");
    __builtin_unreachable();
}
