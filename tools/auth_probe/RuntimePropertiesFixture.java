import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Map;
import java.util.Properties;
import com.arjuna.ats.arjuna.common.CoreEnvironmentBean;
import com.arjuna.ats.arjuna.common.arjPropertyManager;
import com.arjuna.ats.arjuna.utils.Utility;
import com.arjuna.common.internal.util.propertyservice.BeanPopulator;
import com.arjuna.common.util.propertyservice.PropertiesFactory;
import io.quarkus.narayana.jta.runtime.NarayanaJtaRecorder;

/** Calls the original installer; reflection here only reads the original caches. */
public final class RuntimePropertiesFixture {
    static final String KEY = "CoreEnvironmentBean.processImplementationClassName";
    static final String PREFIX = "com.arjuna.ats.internal.arjuna.utils.";
    static final String UUID = PREFIX + "UuidProcessId";
    static final String SOCKET = PREFIX + "SocketProcessId";
    static final String FACTORY = "io.quarkus.narayana.jta.runtime.QuarkusPropertiesFactory";

    static void require(boolean ok, String why) {
        if (!ok) throw new IllegalStateException(why);
    }

    static Object read(Class<?> type, String name) throws Exception {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(null);
    }

    static String origin(Class<?> type) {
        return type.getProtectionDomain().getCodeSource().getLocation().toExternalForm();
    }

    public static void main(String[] args) throws Exception {
        require(args.length == 1 && (args[0].equals("cold") || args[0].equals("late")), "unknown mode");
        boolean late = args[0].equals("late");
        require(UUID.equals(System.getProperty(KEY)), "initial JVM property differs");
        Map<?, ?> beans = (Map<?, ?>) read(BeanPopulator.class, "beanInstances");
        require(!beans.containsKey(CoreEnvironmentBean.class.getName())
                && read(Utility.class, "processHandle") == null, "initial caches are not empty");
        if (late) {
            require(UUID.equals(arjPropertyManager.getCoreEnvironmentBean().getProcessImplementationClassName()),
                    "original pre-install bean differs");
            Utility.getpid();
        }
        Object beforeBean = beans.get(CoreEnvironmentBean.class.getName());
        Object beforeHandle = read(Utility.class, "processHandle");
        require((beforeBean != null) == late && (beforeHandle != null) == late, "wrong cache timing");
        if (late) System.setProperty(KEY, SOCKET);
        Object beforeDelegate = read(PropertiesFactory.class, "delegatePropertiesFactory");
        require(beforeDelegate == null || !beforeDelegate.getClass().getName().equals(FACTORY), "installer already ran");
        String input = late ? UUID : SOCKET;
        String expected = late ? SOCKET : UUID;
        Properties supplied = new Properties();
        supplied.setProperty(KEY, input);
        new NarayanaJtaRecorder(null).setDefaultProperties(supplied);
        Object delegate = read(PropertiesFactory.class, "delegatePropertiesFactory");
        require(delegate != null && delegate != beforeDelegate && delegate.getClass().getName().equals(FACTORY),
                "original reflective installation did not succeed");
        require(beans.get(CoreEnvironmentBean.class.getName()) == beforeBean
                && read(Utility.class, "processHandle") == beforeHandle, "installation changed caches");
        String effective = PropertiesFactory.getDefaultProperties().getProperty(KEY);
        require(expected.equals(effective) && expected.equals(supplied.getProperty(KEY)), "system property was not consumed");
        CoreEnvironmentBean bean = arjPropertyManager.getCoreEnvironmentBean();
        require(UUID.equals(bean.getProcessImplementationClassName()), "bean did not preserve expected configuration");
        int id = Utility.getpid();
        var implementation = bean.getProcessImplementation();
        require(implementation != null && implementation.getClass().getName().equals(UUID)
                && implementation.getpid() == id && read(Utility.class, "processHandle") == implementation,
                "original Utility/bean implementation differs");
        require(!late || (bean == beforeBean && implementation == beforeHandle), "cached identity changed");
        require(origin(CoreEnvironmentBean.class).equals(origin(Utility.class)), "Narayana origins differ");
        String line = String.join("\t", args[0], delegate.getClass().getName(), origin(delegate.getClass()),
                origin(NarayanaJtaRecorder.class), origin(CoreEnvironmentBean.class), effective, System.getProperty(KEY),
                bean.getProcessImplementationClassName(), implementation.getClass().getName(), Integer.toString(id),
                Integer.toString(implementation.getpid()), Boolean.toString(beforeBean != null),
                Boolean.toString(beforeHandle != null), Boolean.toString(bean == beforeBean),
                Boolean.toString(implementation == beforeHandle), "true", "true", input) + "\n";
        Files.writeString(Path.of("ready.txt"), line, StandardOpenOption.CREATE_NEW);
        Thread.sleep(120_000);
    }
}
