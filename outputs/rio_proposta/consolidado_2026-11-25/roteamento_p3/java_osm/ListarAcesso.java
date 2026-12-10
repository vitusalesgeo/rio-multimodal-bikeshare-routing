// 04/12: lista, a partir do PBF da rede, (1) vias caminháveis/cicláveis com tags de acesso ou horário e (2) áreas fechadas
// candidatas a acesso restrito (militar, cemitério, parque com horário, campus, condomínio, hospital etc.) e (3) portões.
// Uso: java -cp r5-all.jar;. ListarAcesso rio.osm.pbf saida_prefixo
import com.conveyal.osmlib.Node;
import com.conveyal.osmlib.OSM;
import com.conveyal.osmlib.Way;
import java.io.PrintWriter;
import java.util.Map;

public class ListarAcesso {
    static String t(Way w, String k) { String v = w.getTag(k); return v == null ? "" : v.replace(";", "|").replace(",", " ").replace("\"", ""); }
    static String tn(Node n, String k) { String v = n.getTag(k); return v == null ? "" : v.replace(";", "|").replace(",", " ").replace("\"", ""); }

    public static void main(String[] a) throws Exception {
        OSM osm = new OSM(null);
        osm.intersectionDetection = false;
        osm.readFromFile(a[0]);
        try (PrintWriter vias = new PrintWriter(a[1] + "_vias.csv", "UTF-8");
             PrintWriter areas = new PrintWriter(a[1] + "_areas.csv", "UTF-8");
             PrintWriter port = new PrintWriter(a[1] + "_portoes.csv", "UTF-8")) {
            vias.println("way_id,highway,access,foot,bicycle,motor_vehicle,opening_hours,name,wkt");
            areas.println("way_id,tipo,access,opening_hours,name,wkt");
            for (Map.Entry<Long, Way> e : osm.ways.entrySet()) {
                Way w = e.getValue();
                String hw = t(w, "highway");
                StringBuilder sb = new StringBuilder();
                boolean ok = true;
                for (long nid : w.nodes) {
                    Node n = osm.nodes.get(nid);
                    if (n == null) { ok = false; break; }
                    if (sb.length() > 0) sb.append(" ");
                    sb.append(n.getLon()).append(" ").append(n.getLat());
                }
                if (!ok) continue;
                if (!hw.isEmpty()) {
                    String ac = t(w, "access"), fo = t(w, "foot"), bi = t(w, "bicycle"), oh = t(w, "opening_hours");
                    if (!ac.isEmpty() || !fo.isEmpty() || !bi.isEmpty() || !oh.isEmpty())
                        vias.println(e.getKey() + "," + hw + "," + ac + "," + fo + "," + bi + "," + t(w, "motor_vehicle") + "," + oh + ",\"" + t(w, "name") + "\",\"LINESTRING(" + sb + ")\"");
                }
                boolean fechado = w.nodes.length >= 4 && w.nodes[0] == w.nodes[w.nodes.length - 1];
                if (fechado && hw.isEmpty()) {
                    String tipo = "";
                    String lu = t(w, "landuse"), am = t(w, "amenity"), le = t(w, "leisure"), ac = t(w, "access"), oh = t(w, "opening_hours");
                    if (lu.equals("military") || !t(w, "military").isEmpty()) tipo = "militar";
                    else if (am.equals("grave_yard") || lu.equals("cemetery")) tipo = "cemiterio";
                    else if (am.equals("university") || am.equals("college") || am.equals("school")) tipo = "ensino";
                    else if (am.equals("hospital")) tipo = "hospital";
                    else if (am.equals("prison")) tipo = "prisao";
                    else if (le.equals("park") || le.equals("garden") || t(w, "boundary").equals("protected_area")) tipo = "parque";
                    else if (lu.equals("residential") && (ac.equals("private") || ac.equals("no"))) tipo = "condominio";
                    else if (lu.equals("industrial") || lu.equals("port") || am.equals("ferry_terminal") || t(w, "aeroway").equals("aerodrome")) tipo = "industrial_porto";
                    else if (ac.equals("private") || ac.equals("no") || ac.equals("customers")) tipo = "outro_restrito";
                    if (!tipo.isEmpty())
                        areas.println(e.getKey() + "," + tipo + "," + ac + "," + oh + ",\"" + t(w, "name") + "\",\"POLYGON((" + sb + "))\"");
                }
            }
            port.println("node_id,barrier,access,foot,bicycle,opening_hours,lon,lat");
            for (Map.Entry<Long, Node> e : osm.nodes.entrySet()) {
                Node n = e.getValue();
                if (!n.hasTag("barrier")) continue;
                String b = tn(n, "barrier");
                if (!(b.equals("gate") || b.equals("lift_gate") || b.equals("turnstile") || b.equals("entrance") || b.equals("swing_gate") || b.equals("sliding_gate"))) continue;
                port.println(e.getKey() + "," + b + "," + tn(n, "access") + "," + tn(n, "foot") + "," + tn(n, "bicycle") + "," + tn(n, "opening_hours") + "," + n.getLon() + "," + n.getLat());
            }
        }
        System.out.println("ok");
    }
}
