import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import com.arjuna.ats.arjuna.common.arjPropertyManager;
import com.arjuna.ats.arjuna.utils.Utility;

/** Isolated component consumer. Does not start Keycloak or create transactions. */
public final class ProcessIdFixture {
    public static void main(String[] args) throws Exception {
        if (args.length != 1 || !(args[0].equals("default") || args[0].equals("uuid"))) {
            throw new IllegalArgumentException("unknown fixture mode");
        }
        int value = Utility.getpid();
        var bean = arjPropertyManager.getCoreEnvironmentBean();
        var implementation = bean.getProcessImplementation();
        if (implementation == null || value != implementation.getpid()) {
            throw new IllegalStateException("Utility and bean do not share the implementation");
        }
        String origin = implementation.getClass().getProtectionDomain().getCodeSource()
                .getLocation().toExternalForm();
        String line = String.join("\t", args[0], implementation.getClass().getName(),
                Integer.toString(value), Integer.toString(implementation.getpid()),
                Integer.toString(bean.getSocketProcessIdPort()),
                Integer.toString(bean.getSocketProcessIdMaxPorts()), origin) + "\n";
        Files.writeString(Path.of("ready.txt"), line, StandardOpenOption.CREATE_NEW);
        Thread.sleep(120_000);
    }
}
