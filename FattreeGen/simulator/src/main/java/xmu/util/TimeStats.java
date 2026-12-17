package xmu.util;

import java.util.concurrent.atomic.AtomicLong;

public final class TimeStats {
    private static final AtomicLong IO_TIME_NS = new AtomicLong(0);

    private TimeStats() {
    }

    public static void reset() {
        IO_TIME_NS.set(0);
    }

    public static void addIoTime(long elapsedNs) {
        IO_TIME_NS.addAndGet(elapsedNs);
    }

    public static void recordIoTime(Runnable task) {
        long start = System.nanoTime();
        try {
            task.run();
        } finally {
            long end = System.nanoTime();
            addIoTime(end - start);
        }
    }

    public static double getIoTimeMs() {
        return IO_TIME_NS.get() / 1_000_000.0;
    }

    public static double getSimulateTimeMs(long totalTimeNs) {
        long simulateTimeNs = totalTimeNs - IO_TIME_NS.get();
        return simulateTimeNs / 1_000_000.0;
    }

    public static void printReport(long totalTimeNs) {
        System.out.printf(java.util.Locale.ROOT, "Simulation time: %.3f ms%nIO time: %.3f ms%n",
                getSimulateTimeMs(totalTimeNs), getIoTimeMs());
    }
}
