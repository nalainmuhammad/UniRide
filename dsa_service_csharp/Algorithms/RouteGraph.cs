namespace UniRide.DSA.Algorithms;

/// <summary>
/// Represents a weighted directed edge in the campus road network graph.
/// CongestionFactor dynamically scales base weight (km distance or timetable minutes) to reflect live traffic conditions.
/// IsClosed marks blocked/closed road segments that pathfinding must avoid.
/// </summary>
public readonly record struct WeightedEdge(
    int TargetNode,
    double DistanceKm,
    double CongestionFactor,
    bool IsClosed = false,
    double? TravelMinutes = null)
{
    public double BaseWeight => TravelMinutes ?? DistanceKm;
    public double EffectiveCost => BaseWeight * CongestionFactor;
}

/// <summary>
/// High-performance geospatial road network graph supporting:
/// - Dijkstra's shortest-path algorithm (exact, O(E log V))
/// - A* search with Haversine great-circle heuristic (optimal, O(E log V))
/// - Dynamic congestion weight updates and closed-road detours
/// </summary>
public class RouteGraph
{
    private readonly Dictionary<int, List<WeightedEdge>> _adjacencyList = new();
    private readonly Dictionary<int, (double Lat, double Lng)?> _nodeCoordinates = new();

    public int NodeCount => _nodeCoordinates.Count;
    public int EdgeCount => _adjacencyList.Values.Sum(edges => edges.Count);
    public bool AllNodesHaveCoordinates => _nodeCoordinates.Count > 0 && _nodeCoordinates.Values.All(c => c.HasValue);
    public bool UsesTimeIntervals { get; set; }

    public void AddNode(int nodeId, double? lat, double? lng)
    {
        _nodeCoordinates[nodeId] = (lat.HasValue && lng.HasValue) ? (lat.Value, lng.Value) : null;
        if (!_adjacencyList.ContainsKey(nodeId))
            _adjacencyList[nodeId] = new List<WeightedEdge>();
    }

    public void AddEdge(
        int fromNode,
        int toNode,
        double distanceKm,
        double congestionFactor = 1.0,
        bool isClosed = false,
        double? travelMinutes = null)
    {
        if (!_adjacencyList.ContainsKey(fromNode))
            _adjacencyList[fromNode] = new List<WeightedEdge>();

        _adjacencyList[fromNode].Add(new WeightedEdge(toNode, distanceKm, congestionFactor, isClosed, travelMinutes));
    }

    /// <summary>
    /// Updates congestion factor (and optional closed state) on edges between two nodes.
    /// </summary>
    public void UpdateCongestion(int fromNode, int toNode, double newCongestionFactor, bool isClosed = false)
    {
        if (!_adjacencyList.TryGetValue(fromNode, out var edges)) return;

        for (int i = 0; i < edges.Count; i++)
        {
            if (edges[i].TargetNode == toNode)
            {
                edges[i] = new WeightedEdge(toNode, edges[i].DistanceKm, newCongestionFactor, isClosed, edges[i].TravelMinutes);
                break;
            }
        }
    }

    /// <summary>
    /// Dijkstra's algorithm — computes exact shortest path without heuristic.
    /// Time: O((V + E) log V) with priority queue.
    /// </summary>
    public PathResult FindShortestPathDijkstra(int startNode, int goalNode)
    {
        if (!_nodeCoordinates.ContainsKey(startNode) || !_nodeCoordinates.ContainsKey(goalNode))
            return PathResult.NoPath();

        var dist = new Dictionary<int, double> { [startNode] = 0 };
        var cameFrom = new Dictionary<int, int>();
        var settled = new HashSet<int>();
        var pq = new PriorityQueue<int, double>();

        pq.Enqueue(startNode, 0);

        while (pq.Count > 0)
        {
            var current = pq.Dequeue();
            if (!settled.Add(current)) continue;

            if (current == goalNode)
                return BuildResult(cameFrom, dist, startNode, goalNode, settled.Count);

            if (!_adjacencyList.TryGetValue(current, out var edges)) continue;

            foreach (var edge in edges)
            {
                if (edge.IsClosed) continue;
                var newDist = dist[current] + edge.EffectiveCost;
                if (!dist.ContainsKey(edge.TargetNode) || newDist < dist[edge.TargetNode])
                {
                    dist[edge.TargetNode] = newDist;
                    cameFrom[edge.TargetNode] = current;
                    pq.Enqueue(edge.TargetNode, newDist);
                }
            }
        }

        return PathResult.NoPath(settled.Count);
    }

    /// <summary>
    /// A* search — uses scaled Haversine great-circle distance as an admissible heuristic
    /// only when verified coordinates and km weights are present. Otherwise delegates to Dijkstra
    /// rather than inventing spatial heuristics.
    /// </summary>
    public PathResult FindOptimalPathAStar(int startNode, int goalNode)
    {
        if (!_nodeCoordinates.ContainsKey(startNode) || !_nodeCoordinates.ContainsKey(goalNode))
            return PathResult.NoPath();

        if (!AllNodesHaveCoordinates || UsesTimeIntervals)
            return FindShortestPathDijkstra(startNode, goalNode);

        var gScore = new Dictionary<int, double> { [startNode] = 0 };
        var cameFrom = new Dictionary<int, int>();
        var settled = new HashSet<int>();
        var pq = new PriorityQueue<int, double>();

        // Scale the heuristic to the smallest open edge-cost/geodesic ratio.
        // This remains admissible even when congestion != 1 or edges are schematic.
        var scale = 1.0;
        foreach (var (from, edges) in _adjacencyList)
        {
            foreach (var edge in edges)
            {
                if (edge.IsClosed) continue;
                var straight = HaversineDistance(from, edge.TargetNode);
                if (straight > 0) scale = Math.Min(scale, edge.EffectiveCost / straight);
            }
        }

        pq.Enqueue(startNode, scale * HaversineDistance(startNode, goalNode));

        while (pq.Count > 0)
        {
            var current = pq.Dequeue();
            if (!settled.Add(current)) continue;

            if (current == goalNode)
                return BuildResult(cameFrom, gScore, startNode, goalNode, settled.Count);

            if (!_adjacencyList.TryGetValue(current, out var edges)) continue;

            foreach (var edge in edges)
            {
                if (edge.IsClosed) continue;
                var tentativeG = gScore[current] + edge.EffectiveCost;
                if (!gScore.ContainsKey(edge.TargetNode) || tentativeG < gScore[edge.TargetNode])
                {
                    cameFrom[edge.TargetNode] = current;
                    gScore[edge.TargetNode] = tentativeG;
                    var f = tentativeG + scale * HaversineDistance(edge.TargetNode, goalNode);
                    pq.Enqueue(edge.TargetNode, f);
                }
            }
        }

        return PathResult.NoPath(settled.Count);
    }

    /// <summary>
    /// Haversine formula — computes great-circle distance (km) between two GPS coordinates.
    /// </summary>
    private double HaversineDistance(int nodeA, int nodeB)
    {
        var coordA = _nodeCoordinates[nodeA];
        var coordB = _nodeCoordinates[nodeB];
        if (!coordA.HasValue || !coordB.HasValue) return 0.0;
        var (lat1, lon1) = coordA.Value;
        var (lat2, lon2) = coordB.Value;

        const double R = 6371.0;
        var dLat = ToRadians(lat2 - lat1);
        var dLon = ToRadians(lon2 - lon1);

        var a = Math.Sin(dLat / 2) * Math.Sin(dLat / 2) +
                Math.Cos(ToRadians(lat1)) * Math.Cos(ToRadians(lat2)) *
                Math.Sin(dLon / 2) * Math.Sin(dLon / 2);

        return R * 2.0 * Math.Atan2(Math.Sqrt(a), Math.Sqrt(1.0 - a));
    }

    private static double ToRadians(double degrees) => degrees * Math.PI / 180.0;

    private PathResult BuildResult(
        Dictionary<int, int> cameFrom,
        Dictionary<int, double> costs,
        int start,
        int goal,
        int nodesVisited)
    {
        var path = new List<int> { goal };
        var current = goal;

        while (cameFrom.ContainsKey(current))
        {
            current = cameFrom[current];
            path.Insert(0, current);
        }

        if (path[0] != start) return PathResult.NoPath(nodesVisited);

        var totalDistance = UsesTimeIntervals
            ? 0.0
            : Enumerable.Range(0, path.Count - 1).Sum(i =>
                _adjacencyList[path[i]]
                    .Where(e => !e.IsClosed && e.TargetNode == path[i + 1])
                    .MinBy(e => e.EffectiveCost).DistanceKm);
        // When weighted by source travel-time intervals (minutes), cost IS the estimated minutes;
        // otherwise estimate ETA at ~30 km/h average campus speed using congestion-weighted km cost.
        var totalCost = costs.GetValueOrDefault(goal, 0);
        var etaMinutes = UsesTimeIntervals ? totalCost : (totalCost / 30.0) * 60.0;

        return new PathResult(path, Math.Round(totalDistance, 3), Math.Round(etaMinutes, 1), nodesVisited);
    }
}

/// <summary>
/// Immutable result of a pathfinding computation.
/// </summary>
public record PathResult(List<int> Path, double TotalDistanceKm, double EstimatedMinutes, int NodesVisited = 0)
{
    public bool Found => Path.Count > 0;
    public void Deconstruct(out List<int> path, out double totalDistanceKm, out double estimatedMinutes)
    {
        path = Path;
        totalDistanceKm = TotalDistanceKm;
        estimatedMinutes = EstimatedMinutes;
    }
    public static PathResult NoPath(int nodesVisited = 0) => new(new List<int>(), 0, 0, nodesVisited);
}
