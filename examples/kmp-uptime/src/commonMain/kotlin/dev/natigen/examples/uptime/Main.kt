package dev.natigen.examples.uptime

/** Prints `uptime_seconds=<n>`, a line that scripts/e2e.py parses. */
fun main() {
    val seconds = systemUptimeSeconds()
    if (seconds == null) {
        println("not supported on this platform")
    } else {
        println("uptime_seconds=$seconds")
    }
}
