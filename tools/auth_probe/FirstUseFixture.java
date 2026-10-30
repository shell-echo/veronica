import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Properties;
import com.arjuna.ats.arjuna.common.arjPropertyManager;
import com.arjuna.ats.arjuna.utils.Utility;
import com.arjuna.common.util.propertyservice.PropertiesFactory;
import io.quarkus.narayana.jta.runtime.NarayanaJtaRecorder;
import org.veronica.diagnostics.FirstUseProcess;

/** Exercises the original installer/consumer before admitting an application run. */
public final class FirstUseFixture {
    private static void require(boolean ok) {
        if (!ok) throw new IllegalStateException("original first-use precondition differs");
    }

    public static void main(String[] args) throws Exception {
        String name = FirstUseProcess.class.getName();
        String key = "CoreEnvironmentBean.processImplementationClassName";
        require(name.equals(System.getProperty(key)));
        new NarayanaJtaRecorder(null).setDefaultProperties(new Properties());
        var field = PropertiesFactory.class.getDeclaredField("delegatePropertiesFactory");
        field.setAccessible(true);
        require(field.get(null).getClass().getName().equals("io.quarkus.narayana.jta.runtime.QuarkusPropertiesFactory"));
        require(name.equals(PropertiesFactory.getDefaultProperties().getProperty(key)));
        var bean = arjPropertyManager.getCoreEnvironmentBean();
        require(name.equals(bean.getProcessImplementationClassName()));
        int value = Utility.getpid();
        var implementation = bean.getProcessImplementation();
        require(implementation.getClass() == FirstUseProcess.class);
        for (int i = 0; i < 32; i++) require(value == Utility.getpid() && value == implementation.getpid());
        try (var files = Files.list(Path.of(System.getProperty("veronica.diagnostic.dir")))) {
            require(files.count() == 1);
        }
        Files.writeString(Path.of("ready.txt"), "CT196_READY\t" + ProcessHandle.current().pid()
                + "\t" + value + "\n", StandardOpenOption.CREATE_NEW);
        Thread.sleep(120_000);
    }
}
