// 04/12: copia um PBF marcando foot=no e/ou bicycle=no nas vias listadas (regra geral de acesso, acesso_regra.py).
// Uso: java -cp r5-all.jar;. RestringirAcesso entrada.pbf saida.pbf acesso_foot_no.txt acesso_bike_no.txt
import com.conveyal.osmlib.OSM;
import com.conveyal.osmlib.Way;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.HashSet;
import java.util.Set;

public class RestringirAcesso {
    static Set<Long> ler(String f) throws Exception {
        Set<Long> ids = new HashSet<>();
        for (String s : Files.readAllLines(Paths.get(f))) if (!s.isBlank()) ids.add(Long.parseLong(s.trim()));
        return ids;
    }

    public static void main(String[] a) throws Exception {
        Set<Long> pe = ler(a[2]), bk = ler(a[3]);
        OSM osm = new OSM(null);
        osm.intersectionDetection = false;
        osm.readFromFile(a[0]);
        int np = 0, nb = 0;
        Set<Long> todos = new HashSet<>(pe); todos.addAll(bk);
        for (Long id : todos) {
            Way w = osm.ways.get(id);
            if (w == null) continue;
            if (pe.contains(id)) { w.addOrReplaceTag("foot", "no"); np++; }
            if (bk.contains(id)) { w.addOrReplaceTag("bicycle", "no"); nb++; }
            osm.ways.put(id, w);
        }
        osm.writeToFile(a[1]);
        System.out.println("vias=" + osm.ways.size() + " foot=no:" + np + "/" + pe.size() + " bicycle=no:" + nb + "/" + bk.size());
    }
}
