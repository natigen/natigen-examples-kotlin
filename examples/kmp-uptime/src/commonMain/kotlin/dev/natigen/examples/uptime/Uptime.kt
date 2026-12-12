package dev.natigen.examples.uptime

/**
 * Seconds since the system booted, or `null` when the platform has no implementation.
 */
expect fun systemUptimeSeconds(): Long?
