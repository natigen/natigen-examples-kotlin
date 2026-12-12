package dev.natigen.examples.uptime

import dev.natigen.examples.machtime.mach_continuous_time
import dev.natigen.examples.machtime.mach_timebase_info
import kotlinx.cinterop.ExperimentalForeignApi
import kotlinx.cinterop.alloc
import kotlinx.cinterop.memScoped
import kotlinx.cinterop.ptr

private const val NANOSECONDS_PER_SECOND = 1_000_000_000uL

/**
 * Seconds since boot, including time spent asleep, from `mach_continuous_time()`.
 * `mach_continuous_time` and `mach_timebase_info` come from the natigen-generated bindings
 * for `<mach/mach_time.h>`.
 */
@OptIn(ExperimentalForeignApi::class)
actual fun systemUptimeSeconds(): Long? = memScoped {
    val timebase = alloc<mach_timebase_info>()
    if (mach_timebase_info(timebase.ptr) != 0) return@memScoped null
    if (timebase.denom == 0u) return@memScoped null
    // Ticks to nanoseconds is ticks * numer / denom. On Apple silicon that is 125/3 per tick, which
    // cannot overflow 64 bits for any realistic uptime.
    val nanoseconds = mach_continuous_time() * timebase.numer.toULong() / timebase.denom.toULong()
    (nanoseconds / NANOSECONDS_PER_SECOND).toLong()
}
