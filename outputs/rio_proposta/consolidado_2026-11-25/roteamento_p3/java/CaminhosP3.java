import java.lang.reflect.Field;
import java.text.ParseException;
import java.util.concurrent.ForkJoinPool;
import org.ipea.r5r.R5RCore;
import org.ipea.r5r.RDataFrame;
import org.ipea.r5r.RoutingProperties;
import org.ipea.r5r.Process.TravelTimeMatrixComputer;
import org.ipea.r5r.R5.R5TravelTimeComputer;
import com.conveyal.r5.api.util.SearchType;

/** P3: igual ao CaminhosExpansao (expansao_800x8), com caminhada máxima por trecho de acesso/egresso e número máximo
 *  de embarques parametrizáveis (C1_BASE 15/3, C1_FLEX 20/4) e com o detalhe de cada embarque (linha, paradas e
 *  tempo embarcado) para as regras de trecho curto e de reembarque na mesma linha. Devolve todos os caminhos
 *  (templates) encontrados pelo RAPTOR para o minuto de partida, não só o mais rápido. */
public class CaminhosP3 extends TravelTimeMatrixComputer {
    private final int maxWalkMin;
    private static RoutingProperties properties(R5RCore core, int maxRides) throws Exception {
        Field field = R5RCore.class.getDeclaredField("routingProperties");
        field.setAccessible(true);
        RoutingProperties p = (RoutingProperties) field.get(core);
        p.walkSpeed = 4.8 / 3.6; p.bikeSpeed = 12 / 3.6; p.maxRides = maxRides; p.maxLevelTrafficStress = 4;
        p.timeWindowSize = 1; p.numberOfMonteCarloDraws = 1; p.expandedTravelTimes = true; p.travelTimesBreakdown = true;
        p.percentiles = new int[]{50}; p.cutoffs = new int[]{210}; p.searchType = SearchType.DEPART_FROM;
        return p;
    }
    public CaminhosP3(R5RCore core, int threads, int maxWalkMin, int maxRides) throws Exception {
        super(new ForkJoinPool(threads), properties(core, maxRides));
        this.maxWalkMin = maxWalkMin;
    }
    private String clean(String id) { return id.substring(id.indexOf(':') + 1); }
    @Override protected RDataFrame buildDataFrameStructure(String id, int size) {
        RDataFrame frame = new RDataFrame();
        for (String key : new String[]{"from_id", "to_id", "routes", "first_board", "first_alight", "last_board", "last_alight", "ride_secs", "boards", "alights"})
            frame.addStringColumn(key, "");
        for (String key : new String[]{"total_s", "access_s", "wait_s", "ride_s", "transfer_s", "egress_s", "rides",
                "first_board_s", "first_alight_s", "last_board_s", "last_alight_s"})
            frame.addIntegerColumn(key, 0);
        return frame;
    }
    @Override protected RDataFrame runProcess(int origin) throws ParseException {
        var task = buildRegionalTask(origin);
        var result = new R5TravelTimeComputer(task, transportNetwork).computeTravelTimes();
        RDataFrame frame = buildDataFrameStructure(fromIds[origin], 0);
        if (result.paths == null) return frame;
        var layer = transportNetwork.transitLayer;
        for (int dest = 0; dest < nDestinations; dest++) {
            var matches = result.paths.iterationsForPathTemplates[dest];
            if (matches == null) continue;
            for (var route : matches.keySet()) {
                var s = route.stopSequence;
                int rides = route.routes.size();
                if (rides == 0) continue;
                StringBuilder lines = new StringBuilder(), rs = new StringBuilder(), bs = new StringBuilder(), as = new StringBuilder();
                for (int i = 0; i < rides; i++) {
                    if (i > 0) { lines.append('|'); rs.append('|'); bs.append('|'); as.append('|'); }
                    lines.append(clean(layer.routes.get(route.routes.get(i)).route_id));
                    rs.append(s.rideTimesSeconds.get(i));
                    bs.append(clean(layer.stopIdForIndex.get(s.boardStops.get(i))));
                    as.append(clean(layer.stopIdForIndex.get(s.alightStops.get(i))));
                }
                for (var it : matches.get(route)) {
                    if (it.departureTime != task.fromTime || it.totalTime > 12600) continue;
                    int access = s.access == null ? 0 : s.access.time;
                    int egress = s.egress == null ? 0 : s.egress.time;
                    int firstBoard = it.departureTime + access + it.waitTimes.get(0);
                    int lastAlight = it.departureTime + it.totalTime - egress;
                    frame.append();
                    frame.set("from_id", fromIds[origin]); frame.set("to_id", toIds[dest]); frame.set("routes", lines.toString());
                    frame.set("ride_secs", rs.toString()); frame.set("boards", bs.toString()); frame.set("alights", as.toString());
                    frame.set("first_board", clean(layer.stopIdForIndex.get(s.boardStops.get(0))));
                    frame.set("first_alight", clean(layer.stopIdForIndex.get(s.alightStops.get(0))));
                    frame.set("last_board", clean(layer.stopIdForIndex.get(s.boardStops.get(rides - 1))));
                    frame.set("last_alight", clean(layer.stopIdForIndex.get(s.alightStops.get(rides - 1))));
                    frame.set("total_s", it.totalTime); frame.set("access_s", access); frame.set("wait_s", it.waitTimes.sum());
                    frame.set("ride_s", s.rideTimesSeconds.sum()); frame.set("transfer_s", s.transferTime(it)); frame.set("egress_s", egress);
                    frame.set("rides", rides);
                    frame.set("first_board_s", firstBoard); frame.set("first_alight_s", firstBoard + s.rideTimesSeconds.get(0));
                    frame.set("last_board_s", lastAlight - s.rideTimesSeconds.get(rides - 1)); frame.set("last_alight_s", lastAlight);
                }
            }
        }
        return frame;
    }
    public RDataFrame calculate(String[] from, double[] fy, double[] fx, String[] to, double[] ty, double[] tx,
                                String date, String time) throws Exception {
        setOrigins(from, fy, fx); setDestinations(to, ty, tx);
        setModes("WALK", "WALK", "TRANSIT;TRAM;SUBWAY;RAIL;BUS;FERRY;CABLE_CAR;GONDOLA;FUNICULAR", "WALK");
        setDepartureDateTime(date, time);
        setTripDuration(maxWalkMin, 15, 120, 210);
        return run();
    }
}
