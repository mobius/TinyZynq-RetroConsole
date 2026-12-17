# Orbit input only. No register addresses or scripts accepted from a profile.
set dry [expr {[info exists ::env(ORBIT_TEST)] && $::env(ORBIT_TEST) eq "1"}]
set epoch 0
set last ""
if {!$dry} {
    connect -url tcp:localhost:3121
    set chain [jtag targets]
    if {[regexp -all -nocase {xc7z0(10|20)} $chain chip] != 1} {error "Expected exactly one TinyZynq"}
    if {![string equal -nocase $chip [lindex $argv 0]]} {error "Device mismatch: $chip"}
    targets -set -filter {name =~ "APU"}
    configparams force-mem-accesses 1
}
proc keyboard {w} {
    global epoch
    mwr 0x0f000900 [expr {$epoch+1}]
    mwr 0x0f000904 $w
    set epoch [expr {($epoch+2)&0xffffffff}]
    mwr 0x0f000900 $epoch
}
proc neutral {} {
    global last dry
    if {$dry} return
    if {$last eq "K"} {keyboard [lrepeat 16 0]}
    if {$last eq "F"} {mwr 0x0f0008c0 [list 1 0 0 0 0 1 0x46505333 1]}
    mwr 0x0f000800 0
}
neutral
puts READY
flush stdout
try {
    while {[gets stdin line]>=0} {
        if {$line eq "QUIT"} break
        if {![regexp {^[PFKD]( [0-9A-F]{8})+$} $line]} {error "bad input"}
        set mode [lindex $line 0]
        set words {}
        foreach v [lrange $line 1 end] {lappend words 0x$v}
        if {[llength $words] != [dict get {P 1 F 8 K 17 D 1} $mode]} {error "packet size"}
        if {$mode eq "D"} {
            set v [lindex $words 0]
            if {$v>4095 && (($v&0xf000)!=0xd000 || ($v>>24)>=192)} {error "bad DS pen packet"}
        }
        if {$mode ne $last} {neutral;set last $mode}
        if {!$dry} {
            if {$mode eq "F"} {
                mwr 0x0f0008c0 $words
            } else {
                if {$mode eq "K"} {keyboard [lrange $words 1 end]}
                if {$mode eq "D"} {
                    mwr 0x0f000800 [lindex $words 0]
                } else {
                    mwr 0x0f000800 [expr {[lindex $words 0]&65535}]
                }
            }
        }
        puts ACK
        flush stdout
    }
} finally {
    catch {neutral}
    if {!$dry} {disconnect}
}
