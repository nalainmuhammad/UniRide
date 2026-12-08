namespace UniRide.DSA.DTOs;

public record NodeDTO(int Id, double? Latitude = null, double? Longitude = null, string? Name = null);
public record EdgeDTO(
    int From,
    int To,
    double DistanceKm = 0.0,
    double CongestionFactor = 1.0,
    bool IsClosed = false,
    double? TravelMinutes = null);
public record StopDTO(int Id, string Name, double Latitude, double Longitude);

public record SnapshotRouteRequest(
    int StartNode,
    int GoalNode,
    List<NodeDTO> Nodes,
    List<EdgeDTO> Edges,
    string Algorithm = "astar",
    string WeightUnit = "km");
public record SnapshotNearestRequest(double Latitude, double Longitude, List<StopDTO> Stops, int K = 3);
public record SnapshotSearchRequest(string Query, List<string> Words, int MaxResults = 5);
public record SnapshotBloomRequest(string Token, List<string> ActiveTokens);
