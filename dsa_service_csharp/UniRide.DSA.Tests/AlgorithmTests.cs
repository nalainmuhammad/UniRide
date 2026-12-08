using UniRide.DSA.Algorithms;
using Xunit;

namespace UniRide.DSA.Tests;

public class AlgorithmTests
{
    [Fact]
    public void RouteGraph_AStar_SelectsMinimumCongestionCost()
    {
        var graph = new RouteGraph();
        graph.AddNode(1, 33.5989, 73.0531); // Saddar
        graph.AddNode(2, 33.6631, 73.0848); // Faizabad
        graph.AddNode(3, 33.6934, 73.0645); // Zero Point
        graph.AddNode(4, 33.6555, 73.0153); // Campus Terminal

        graph.AddEdge(1, 2, 8.2, 1.0);
        graph.AddEdge(2, 3, 4.5, 1.2);
        graph.AddEdge(3, 4, 5.1, 1.0);
        graph.AddEdge(1, 4, 18.0, 1.0);

        var result = graph.FindOptimalPathAStar(1, 4);
        // The multi-edge path is shorter geographically (17.8 km), but its
        // congestion-weighted cost is 18.7 (37.4 min at 30 km/h).
        // The direct edge costs 18.0 -> 36.0 estimated minutes at 30 km/h.
        Assert.Equal(new[] { 1, 4 }, result.Path);
        Assert.Equal(18.0, result.TotalDistanceKm, precision: 6);
        Assert.Equal(36.0, result.EstimatedMinutes, precision: 6);
        Assert.True(result.NodesVisited >= 2);
    }

    [Fact]
    public void RouteGraph_ComparesDijkstraAndAStar_AcrossNormalBusyAndClosedRoad()
    {
        var graph = new RouteGraph();
        graph.AddNode(1, 31.5799, 74.3563); // UET Gate
        graph.AddNode(2, 31.5850, 74.3700); // Stop B
        graph.AddNode(3, 31.5920, 74.3850); // Stop C
        graph.AddNode(4, 31.5700, 74.3450); // Detour D (away from goal)
        graph.AddNode(5, 31.5600, 74.3350); // Detour E

        graph.AddEdge(1, 2, 1.5, 1.0);
        graph.AddEdge(2, 3, 1.8, 1.0);
        graph.AddEdge(1, 4, 1.4, 1.0);
        graph.AddEdge(4, 5, 1.4, 1.0);
        graph.AddEdge(4, 3, 4.0, 1.0);

        var dijkstraNormal = graph.FindShortestPathDijkstra(1, 3);
        var astarNormal = graph.FindOptimalPathAStar(1, 3);
        Assert.Equal(dijkstraNormal.Path, astarNormal.Path);
        Assert.Equal(new[] { 1, 2, 3 }, astarNormal.Path);
        Assert.True(astarNormal.NodesVisited <= dijkstraNormal.NodesVisited);

        // Busy case: 1->2 becomes heavily congested (4x), so 1->4->3 (5.4 km) beats 1->2->3 (6.0 + 1.8 = 7.8)
        graph.UpdateCongestion(1, 2, 4.0);
        var dijkstraBusy = graph.FindShortestPathDijkstra(1, 3);
        var astarBusy = graph.FindOptimalPathAStar(1, 3);
        Assert.Equal(new[] { 1, 4, 3 }, astarBusy.Path);
        Assert.Equal(dijkstraBusy.TotalDistanceKm, astarBusy.TotalDistanceKm);

        // Closed-road case: close 1->4 as well, so only 1->2->3 remains open
        graph.UpdateCongestion(1, 4, 1.0, isClosed: true);
        var astarClosed = graph.FindOptimalPathAStar(1, 3);
        Assert.Equal(new[] { 1, 2, 3 }, astarClosed.Path);
    }

    [Fact]
    public void KDTree_MatchesLinearScan_OnLargerDataset()
    {
        var rng = new Random(42);
        var stops = new List<SpatialPoint>();
        for (int i = 1; i <= 2000; i++)
        {
            stops.Add(new SpatialPoint
            {
                Id = i,
                Name = $"Stop-{i}",
                Latitude = 31.45 + rng.NextDouble() * 0.25,
                Longitude = 74.20 + rng.NextDouble() * 0.25
            });
        }

        var tree = new KDTree();
        tree.Build(new List<SpatialPoint>(stops));

        double qLat = 31.5799, qLng = 74.3563;
        var kdNearest = tree.FindKNearest(qLat, qLng, 5);
        var linearNearest = KDTree.FindKNearestLinear(stops, qLat, qLng, 5);

        Assert.Equal(5, kdNearest.Count);
        Assert.Equal(linearNearest.Select(s => s.Id), kdNearest.Select(s => s.Id));
    }

    [Fact]
    public void TrieAndBKTree_SuggestPrefixAndCorrectTypos()
    {
        var trie = new Trie();
        var bkTree = new BKTree();
        var stopNames = new[] { "UET Main Gate", "Baghbanpura", "Garhi Shahu", "Railway Station", "Mughalpura" };
        foreach (var name in stopNames)
        {
            trie.Insert(name);
            bkTree.Insert(name);
        }

        var prefixResults = trie.SearchPrefix("Bagh", 5);
        Assert.Contains(prefixResults, r => r.Word == "Baghbanpura");

        // Typo "Bagbanpra" (missing 'h' and 'u' -> edit distance 2)
        var fuzzy = bkTree.Search("Bagbanpra", maxDistance: 2, maxResults: 5);
        Assert.NotEmpty(fuzzy);
        Assert.Equal("Baghbanpura", fuzzy[0].Word);
        Assert.Equal(2, fuzzy[0].EditDistance);
    }

    [Fact]
    public void BloomFilter_ZeroFalseNegativesAndBoundedFalsePositiveRate()
    {
        var filter = new BloomFilter(expectedElements: 2000, falsePositiveRate: 0.01);
        var activePasses = Enumerable.Range(1, 2000).Select(i => $"PASS-2026-{i:D5}").ToList();

        foreach (var pass in activePasses)
            filter.Add(pass);

        // 100% true positives (zero false negatives)
        foreach (var pass in activePasses)
            Assert.True(filter.MightContain(pass), $"False negative detected for {pass}!");

        // Measure empirical false-positive rate against 10,000 non-member tokens
        var nonMembers = Enumerable.Range(1, 10000).Select(i => $"FAKE-TOKEN-{i:D6}");
        var (_, totalProbes, empiricalRate) = filter.MeasureFalsePositiveRate(nonMembers);

        Assert.Equal(10000, totalProbes);
        Assert.True(empiricalRate < 0.025, $"Empirical FPR {empiricalRate:P2} exceeded bound for 1% configured filter.");
    }

    [Fact]
    public void RouteGraph_TimeIntervalsWithoutCoordinates_UsesDijkstraAndHandlesMissingCoords()
    {
        var graph = new RouteGraph { UsesTimeIntervals = true };
        graph.AddNode(1, null, null); // Defence Mor
        graph.AddNode(2, null, null); // Mian Bolay Wala
        graph.AddNode(3, null, null); // Adil Hospital
        graph.AddNode(4, null, null); // UET

        graph.AddEdge(1, 2, 0, 1.0, false, travelMinutes: 2);
        graph.AddEdge(2, 3, 0, 1.0, false, travelMinutes: 1);
        graph.AddEdge(3, 4, 0, 1.0, false, travelMinutes: 15);
        graph.AddEdge(1, 4, 0, 1.0, false, travelMinutes: 40);

        Assert.False(graph.AllNodesHaveCoordinates);
        var dijkstra = graph.FindShortestPathDijkstra(1, 4);
        var fallback = graph.FindOptimalPathAStar(1, 4);

        Assert.Equal(new[] { 1, 2, 3, 4 }, dijkstra.Path);
        Assert.Equal(dijkstra.Path, fallback.Path);
        Assert.Equal(0.0, dijkstra.TotalDistanceKm, precision: 6);
        Assert.Equal(18.0, dijkstra.EstimatedMinutes, precision: 6);
    }

    [Fact]
    public void TrieAndBKTree_PreserveUrduAndEnglishExactStopNames()
    {
        var trie = new Trie();
        var bkTree = new BKTree();
        var stops = new[]
        {
            "UET",
            "Qainchi قینچی",
            "Ghangh chowkگھنگ",
            "Mughal Pura  Chowk",
            "Bouble road",
            "Allama Iqbal Town\n4 # Tainkiٹینکی"
        };
        foreach (var stop in stops)
        {
            trie.Insert(stop);
            bkTree.Insert(stop);
            var asciiPart = new string(stop.TakeWhile(c => c < 0x0600 && c != '\n').ToArray()).Trim();
            if (!string.IsNullOrWhiteSpace(asciiPart) && asciiPart.Length < stop.Length)
                bkTree.InsertKey(asciiPart, stop);
        }

        var prefixUrdu = trie.SearchPrefix("Qain", 5);
        Assert.Single(prefixUrdu);
        Assert.Equal("Qainchi قینچی", prefixUrdu[0].Word);

        var typo = bkTree.Search("Qainche", maxDistance: 2, maxResults: 5);
        Assert.NotEmpty(typo);
        Assert.Equal("Qainchi قینچی", typo[0].Word);

        // Double space preserved literally without normalization
        var exactSpace = trie.SearchPrefix("Mughal Pura  Chowk", 5);
        Assert.Contains(exactSpace, r => r.Word == "Mughal Pura  Chowk");
    }
}
