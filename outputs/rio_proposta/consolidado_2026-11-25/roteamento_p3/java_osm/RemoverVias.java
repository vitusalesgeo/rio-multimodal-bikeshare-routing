// 30/11: copia um PBF removendo as vias listadas (um osm_id por linha). Usado para o Jardim Botânico fechado.
// Uso: java -cp r5-all.jar;. RemoverVias entrada.pbf saida.pbf ids.txt
import com.conveyal.osmlib.OSM;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.HashSet;
import java.util.Set;

public class RemoverVias {
    public static void main(String[] a) throws Exception {
        Set<Long> ids = new HashSet<>();
        for (String s : Files.readAllLines(Paths.get(a[2]))) if (!s.isBlank()) ids.add(Long.parseLong(s.trim()));
        OSM osm = new OSM(null);
        osm.intersectionDetection = false;
        osm.readFromFile(a[0]);
        int n0 = osm.ways.size(), rem = 0;
        for (Long id : ids) if (osm.ways.remove(id) != null) rem++;
        osm.writeToFile(a[1]);
        System.out.println("vias antes=" + n0 + " removidas=" + rem + " de " + ids.size() + " depois=" + osm.ways.size());
    }
}
