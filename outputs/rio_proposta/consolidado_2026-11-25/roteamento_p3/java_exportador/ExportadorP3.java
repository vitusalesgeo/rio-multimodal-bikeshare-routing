import org.ipea.r5r.*;
import org.ipea.r5r.Process.TravelTimeMatrixComputer;
import org.ipea.r5r.R5.R5TravelTimeComputer;
import com.conveyal.r5.OneOriginResult;
import com.conveyal.r5.analyst.cluster.PathResult;
import com.conveyal.r5.transit.path.RouteSequence;
import com.conveyal.r5.transit.path.StopSequence;
import java.util.concurrent.ForkJoinPool;
import java.lang.reflect.Field;

/** P3 (26/11): Piloto15PathExporter com máximo de embarques e limite de caminhada por trecho parametrizados. */
public class ExportadorP3 extends TravelTimeMatrixComputer {
    private OneOriginResult lastResult;
    private final int walkMin;
    private static RoutingProperties props(R5RCore core, int maxRides) throws Exception {
        Field f=R5RCore.class.getDeclaredField("routingProperties");
        f.setAccessible(true);
        RoutingProperties p=(RoutingProperties)f.get(core);
        p.walkSpeed=4.8/3.6;p.bikeSpeed=12.0/3.6;p.maxRides=maxRides;
        p.maxLevelTrafficStress=4;p.timeWindowSize=1;p.numberOfMonteCarloDraws=1;
        p.expandedTravelTimes=true;p.travelTimesBreakdown=true;
        p.percentiles=new int[]{50};p.cutoffs=new int[]{210};
        p.searchType=com.conveyal.r5.api.util.SearchType.DEPART_FROM;
        return p;
    }
    public ExportadorP3(R5RCore core, int maxRides, int walkMin) throws Exception {
        super(new ForkJoinPool(1),props(core,maxRides));this.walkMin=walkMin;
    }
    private String clean(String s){return s.substring(s.indexOf(':')+1);}
    public String extract(String from,double flat,double flon,String to,double tlat,double tlon,String day,String time) throws Exception {
        setOrigins(new String[]{from},new double[]{flat},new double[]{flon});
        setDestinations(new String[]{to},new double[]{tlat},new double[]{tlon});
        setModes("WALK","WALK","TRANSIT;TRAM;SUBWAY;RAIL;BUS;FERRY;CABLE_CAR;GONDOLA;FUNICULAR","WALK");
        setDepartureDateTime(day,time);setTripDuration(walkMin,walkMin,120,210);
        buildDestinationPointSet();
        var task=buildRegionalTask(0);
        System.err.println("DEBUG "+task.date+" "+task.fromTime+" "+task.toTime+" walk="+task.walkSpeed+" transit="+task.transitModes+" max="+task.maxTripDurationMinutes+" path="+task.includePathResults);
        OneOriginResult result=new R5TravelTimeComputer(task,transportNetwork).computeTravelTimes();
        lastResult=result;
        System.err.println("DEBUG time="+result.travelTimes.getValues()[0][0]+" paths="+(result.paths!=null));
        StringBuilder csv=new StringBuilder("from_id,to_id,path_id,departure_sec,total_sec,access_sec,egress_sec,transfer_sec,ride_index,route_id,board_stop_id,alight_stop_id,ride_sec,wait_sec\n");
        if(result.paths==null)return csv.toString();
        int id=0;
        var paths=result.paths.iterationsForPathTemplates[0];
        for(RouteSequence route:paths.keySet()){
            StopSequence s=route.stopSequence;
            for(PathResult.Iteration it:paths.get(route)){
                id++;
                for(int i=0;i<route.routes.size();i++){
                    csv.append(from).append(',').append(to).append(',').append(id).append(',').append(it.departureTime).append(',').append(it.totalTime).append(',');
                    csv.append(s.access==null?0:s.access.time).append(',').append(s.egress==null?0:s.egress.time).append(',').append(s.transferTime(it)).append(',').append(i+1).append(',');
                    csv.append(clean(transportNetwork.transitLayer.routes.get(route.routes.get(i)).route_id)).append(',');
                    csv.append(clean(transportNetwork.transitLayer.stopIdForIndex.get(s.boardStops.get(i)))).append(',');
                    csv.append(clean(transportNetwork.transitLayer.stopIdForIndex.get(s.alightStops.get(i)))).append(',');
                    csv.append(s.rideTimesSeconds.get(i)).append(',').append(it.waitTimes.get(i)).append('\n');
                }
            }
        }
        return csv.toString();
    }
    private String quote(String s){return "\""+s.replace("\"","\"\"")+"\"";}
    public String shapes() {
        StringBuilder csv=new StringBuilder("path_id,ride_index,pattern_index,trip_id,board_sec,alight_sec,geometry_wkt\n");
        var layer=transportNetwork.transitLayer;
        var active=layer.getActiveServicesForDate(java.time.LocalDate.parse(departureDate));
        int id=0;
        var paths=lastResult.paths.iterationsForPathTemplates[0];
        for(RouteSequence route:paths.keySet())for(PathResult.Iteration it:paths.get(route)){
            id++;var s=route.stopSequence;
            for(int i=0;i<route.routes.size();i++){
                for(int pi=0;pi<layer.tripPatterns.size();pi++){
                    var pattern=layer.tripPatterns.get(pi);
                    if(pattern.routeIndex!=route.routes.get(i))continue;
                    for(int a=0;a<pattern.stops.length;a++)if(pattern.stops[a]==s.boardStops.get(i)){
                        for(int b=a+1;b<pattern.stops.length;b++)if(pattern.stops[b]==s.alightStops.get(i)){
                            String wkt=null;
                            for(var trip:pattern.tripSchedules){
                                if(!active.get(trip.serviceCode))continue;
                                if(trip.arrivals[b]-trip.departures[a]!=s.rideTimesSeconds.get(i))continue;
                                if(trip.departures[a]<it.departureTime||trip.arrivals[b]>it.departureTime+it.totalTime)continue;
                                if(wkt==null){
                                    var hops=pattern.getHopGeometries(layer);
                                    var coords=new java.util.ArrayList<org.locationtech.jts.geom.Coordinate>();
                                    for(int h=a;h<b;h++)for(var c:hops.get(h).getCoordinates()){
                                        if(coords.isEmpty()||!coords.get(coords.size()-1).equals2D(c))coords.add(c);
                                    }
                                    wkt=new org.locationtech.jts.geom.GeometryFactory().createLineString(coords.toArray(new org.locationtech.jts.geom.Coordinate[0])).toText();
                                }
                                csv.append(id).append(',').append(i+1).append(',').append(pi).append(',').append(quote(clean(trip.tripId))).append(',');
                                csv.append(trip.departures[a]).append(',').append(trip.arrivals[b]).append(',').append(quote(wkt)).append('\n');
                            }
                        }
                    }
                }
            }
        }
        return csv.toString();
    }
}
