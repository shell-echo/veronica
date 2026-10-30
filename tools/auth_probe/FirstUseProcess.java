package org.veronica.diagnostics;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.concurrent.atomic.AtomicBoolean;
import com.arjuna.ats.internal.arjuna.utils.UuidProcessId;

/** Temporary Process SPI observation; the original superclass supplies the value. */
public final class FirstUseProcess extends UuidProcessId {
    private static final AtomicBoolean RECORDED = new AtomicBoolean();

    private static String origin(Class<?> type) {
        var source = type.getProtectionDomain().getCodeSource();
        return source == null ? "-" : source.getLocation().toExternalForm();
    }

    @Override
    public int getpid() {
        int value = super.getpid();
        if (RECORDED.compareAndSet(false, true)) {
            try {
                Path directory = Path.of(System.getProperty("veronica.diagnostic.dir"));
                if (!directory.isAbsolute() || !Files.isDirectory(directory, LinkOption.NOFOLLOW_LINKS)
                        || !directory.toRealPath().equals(directory.normalize())) {
                    throw new IllegalStateException("private diagnostic directory required");
                }
                var frames = StackWalker.getInstance(StackWalker.Option.RETAIN_CLASS_REFERENCE)
                        .walk(stream -> stream.filter(f -> f.getDeclaringClass() != FirstUseProcess.class)
                                .limit(33).toList());
                boolean truncated = frames.size() > 32;
                StringBuilder text = new StringBuilder(String.join("\t", "CT196",
                        Long.toString(ProcessHandle.current().pid()), Integer.toString(value),
                        Long.toString(Thread.currentThread().threadId()), Long.toString(System.nanoTime()),
                        Boolean.toString(truncated), origin(FirstUseProcess.class), origin(UuidProcessId.class)));
                text.append('\n');
                for (var frame : frames.subList(0, Math.min(32, frames.size()))) {
                    text.append("F\t").append(frame.getClassName()).append('\t')
                            .append(frame.getMethodName()).append('\t').append(origin(frame.getDeclaringClass()))
                            .append('\n');
                }
                if (text.toString().getBytes(StandardCharsets.UTF_8).length > 16384) {
                    throw new IllegalStateException("diagnostic record exceeds bound");
                }
                Files.writeString(directory.resolve("first-use." + ProcessHandle.current().pid() + ".tsv"),
                        text, StandardOpenOption.CREATE_NEW);
            } catch (Exception error) {
                throw new IllegalStateException("first-use observation failed", error);
            }
        }
        return value;
    }
}
