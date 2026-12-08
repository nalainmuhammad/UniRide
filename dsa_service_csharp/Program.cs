using System.Diagnostics;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using Microsoft.AspNetCore.Server.Kestrel.Https;
using UniRide.DSA.Algorithms;
using UniRide.DSA.DTOs;

var builder = WebApplication.CreateBuilder(args);
builder.Logging.ClearProviders();
builder.Logging.AddJsonConsole();
builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 2 * 1024 * 1024);
if (builder.Configuration.GetValue<bool>("DSA_REQUIRE_MTLS"))
{
    using var pemCertificate = X509Certificate2.CreateFromPemFile(
        builder.Configuration["DSA_SERVER_CERT"] ?? throw new InvalidOperationException("DSA_SERVER_CERT required"),
        builder.Configuration["DSA_SERVER_KEY"] ?? throw new InvalidOperationException("DSA_SERVER_KEY required"));
    // Schannel on Windows needs a key-container-backed certificate. Reimporting
    // a PKCS#12 copy also works on Linux without changing trust-store settings.
    var certificate = X509CertificateLoader.LoadPkcs12(pemCertificate.Export(X509ContentType.Pkcs12), null);
    var authority = X509CertificateLoader.LoadCertificateFromFile(
        builder.Configuration["DSA_CA_CERT"] ?? throw new InvalidOperationException("DSA_CA_CERT required"));
    builder.WebHost.ConfigureKestrel(options => options.ListenAnyIP(5050, listener => listener.UseHttps(https =>
    {
        https.ServerCertificate = certificate;
        https.ClientCertificateMode = ClientCertificateMode.RequireCertificate;
        https.ClientCertificateValidation = (client, _, _) =>
        {
            using var chain = new X509Chain();
            chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;
            chain.ChainPolicy.CustomTrustStore.Add(authority);
            chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
            chain.ChainPolicy.ApplicationPolicy.Add(new Oid("1.3.6.1.5.5.7.3.2"));
            return chain.Build(client);
        };
    })));
}
var internalKey = builder.Configuration["DSA_INTERNAL_API_KEY"];
if (string.IsNullOrWhiteSpace(internalKey) || internalKey.Length < 32)
    throw new InvalidOperationException("Set DSA_INTERNAL_API_KEY to a random value of at least 32 characters.");
var app = builder.Build();
app.Use(async (context, next) =>
{
    if (context.Request.Path == "/api/dsa/health") { await next(); return; }
    var provided = context.Request.Headers["X-Internal-Api-Key"].ToString();
    if (!CryptographicOperations.FixedTimeEquals(SHA256.HashData(Encoding.UTF8.GetBytes(provided)), SHA256.HashData(Encoding.UTF8.GetBytes(internalKey))))
    { context.Response.StatusCode = 401; await context.Response.WriteAsJsonAsync(new { detail = "Internal authentication required." }); return; }
    try { await next(); }
    catch (ArgumentException error)
    { context.Response.StatusCode = 400; await context.Response.WriteAsJsonAsync(new { detail = error.Message }); }
});
app.MapGet("/api/dsa/health", () => Results.Ok(new { status = "healthy", service = "UniRide DSA" }));

static (RouteGraph? Graph, IResult? Error) BuildValidatedGraph(SnapshotRouteRequest req)
{
    if (req.Nodes.Count > 10000 || req.Edges.Count > 50000)
        return (null, Results.BadRequest(new { detail = "Graph too large." }));
    if (req.Algorithm is not ("astar" or "dijkstra") || req.WeightUnit is not ("km" or "minutes"))
        return (null, Results.BadRequest(new { detail = "Invalid algorithm or weight unit." }));
    var ids = req.Nodes.Select(n => n.Id).ToHashSet();
    if (ids.Count != req.Nodes.Count
        || req.Nodes.Any(n =>
            (n.Latitude.HasValue != n.Longitude.HasValue)
            || (n.Latitude.HasValue && (!double.IsFinite(n.Latitude.Value) || Math.Abs(n.Latitude.Value) > 90))
            || (n.Longitude.HasValue && (!double.IsFinite(n.Longitude.Value) || Math.Abs(n.Longitude.Value) > 180))))
        return (null, Results.BadRequest(new { detail = "Invalid graph nodes." }));
    var graph = new RouteGraph();
    foreach (var n in req.Nodes) graph.AddNode(n.Id, n.Latitude, n.Longitude);
    foreach (var e in req.Edges)
    {
        if (!ids.Contains(e.From) || !ids.Contains(e.To)
            || !double.IsFinite(e.DistanceKm) || e.DistanceKm < 0
            || (e.TravelMinutes.HasValue && (!double.IsFinite(e.TravelMinutes.Value) || e.TravelMinutes.Value < 0))
            || !double.IsFinite(e.CongestionFactor) || e.CongestionFactor < 1)
            return (null, Results.BadRequest(new { detail = "Invalid graph edge." }));
        graph.AddEdge(e.From, e.To, e.DistanceKm, e.CongestionFactor, e.IsClosed, e.TravelMinutes);
    }
    graph.UsesTimeIntervals = req.WeightUnit == "minutes" || !graph.AllNodesHaveCoordinates;
    return (graph, null);
}

// Every request owns its algorithm instance. Transactional state stays in Django.
app.MapPost("/api/dsa/route/optimize", (SnapshotRouteRequest req) =>
{
    var (graph, error) = BuildValidatedGraph(req);
    if (error is not null || graph is null) return error!;
    var timer = Stopwatch.StartNew();
    var astarAllowed = graph.AllNodesHaveCoordinates && !graph.UsesTimeIntervals;
    var useDijkstra = req.Algorithm == "dijkstra" || !astarAllowed;
    var result = useDijkstra
        ? graph.FindShortestPathDijkstra(req.StartNode, req.GoalNode)
        : graph.FindOptimalPathAStar(req.StartNode, req.GoalNode);
    timer.Stop();
    return Results.Ok(new
    {
        result.Path,
        TotalDistanceKm = graph.UsesTimeIntervals ? (double?)null : result.TotalDistanceKm,
        result.EstimatedMinutes,
        result.NodesVisited,
        result.Found,
        weightUnit = graph.UsesTimeIntervals ? "minutes" : "km",
        astarAvailable = astarAllowed,
        algorithmUsed = req.Algorithm == "astar" && !astarAllowed ? "dijkstra-fallback" : (useDijkstra ? "dijkstra" : "astar"),
        executionTimeMs = Math.Round(timer.Elapsed.TotalMilliseconds, 4)
    });
});

app.MapPost("/api/dsa/route/compare", (SnapshotRouteRequest req) =>
{
    var (graph, error) = BuildValidatedGraph(req);
    if (error is not null || graph is null) return error!;

    var dijkstraTimer = Stopwatch.StartNew();
    var dijkstra = graph.FindShortestPathDijkstra(req.StartNode, req.GoalNode);
    dijkstraTimer.Stop();

    var astarAvailable = graph.AllNodesHaveCoordinates && !graph.UsesTimeIntervals;
    var weightUnit = graph.UsesTimeIntervals ? "minutes" : "km";

    if (!astarAvailable)
    {
        return Results.Ok(new
        {
            dijkstra.Path,
            TotalDistanceKm = graph.UsesTimeIntervals ? (double?)null : dijkstra.TotalDistanceKm,
            dijkstra.EstimatedMinutes,
            dijkstra.Found,
            nodesVisited = dijkstra.NodesVisited,
            weightUnit,
            astarAvailable = false,
            astarUnavailableReason = "A* geographical heuristic is unavailable without approved stop coordinates; using Dijkstra shortest-time routing.",
            algorithmUsed = "dijkstra-fallback",
            executionTimeMs = Math.Round(dijkstraTimer.Elapsed.TotalMilliseconds, 4),
            comparison = new
            {
                dijkstra = new
                {
                    dijkstra.Path,
                    TotalDistanceKm = graph.UsesTimeIntervals ? (double?)null : dijkstra.TotalDistanceKm,
                    dijkstra.EstimatedMinutes,
                    dijkstra.NodesVisited,
                    dijkstra.Found,
                    executionTimeMs = Math.Round(dijkstraTimer.Elapsed.TotalMilliseconds, 4)
                },
                astar = (object?)null,
                nodesSaved = 0
            }
        });
    }

    var astarTimer = Stopwatch.StartNew();
    var astar = graph.FindOptimalPathAStar(req.StartNode, req.GoalNode);
    astarTimer.Stop();

    return Results.Ok(new
    {
        astar.Path,
        astar.TotalDistanceKm,
        astar.EstimatedMinutes,
        astar.Found,
        nodesVisited = astar.NodesVisited,
        weightUnit,
        astarAvailable = true,
        astarUnavailableReason = (string?)null,
        algorithmUsed = "astar",
        executionTimeMs = Math.Round(astarTimer.Elapsed.TotalMilliseconds, 4),
        comparison = new
        {
            dijkstra = new
            {
                dijkstra.Path,
                dijkstra.TotalDistanceKm,
                dijkstra.EstimatedMinutes,
                dijkstra.NodesVisited,
                dijkstra.Found,
                executionTimeMs = Math.Round(dijkstraTimer.Elapsed.TotalMilliseconds, 4)
            },
            astar = new
            {
                astar.Path,
                astar.TotalDistanceKm,
                astar.EstimatedMinutes,
                astar.NodesVisited,
                astar.Found,
                executionTimeMs = Math.Round(astarTimer.Elapsed.TotalMilliseconds, 4)
            },
            nodesSaved = dijkstra.NodesVisited - astar.NodesVisited
        }
    });
});

app.MapPost("/api/dsa/stops/nearest", (SnapshotNearestRequest req) =>
{
    if (req.K < 1 || req.K > 20 || req.Stops.Count > 10000 || Math.Abs(req.Latitude) > 90 || Math.Abs(req.Longitude) > 180)
        return Results.BadRequest(new { detail = "Invalid coordinates or limit." });
    var points = req.Stops.Select(s => new SpatialPoint { Id = s.Id, Name = s.Name, Latitude = s.Latitude, Longitude = s.Longitude }).ToList();
    var tree = new KDTree();
    tree.Build(points);

    var kdTimer = Stopwatch.StartNew();
    var nearest = tree.FindKNearest(req.Latitude, req.Longitude, req.K);
    kdTimer.Stop();

    var linearTimer = Stopwatch.StartNew();
    _ = KDTree.FindKNearestLinear(points, req.Latitude, req.Longitude, req.K);
    linearTimer.Stop();

    return Results.Ok(new
    {
        nearestStops = nearest.Select(s => new { s.Id, s.Name, s.Latitude, s.Longitude, distanceKm = s.DistanceTo }),
        kdtreeTimeMs = Math.Round(kdTimer.Elapsed.TotalMilliseconds, 4),
        linearScanTimeMs = Math.Round(linearTimer.Elapsed.TotalMilliseconds, 4),
        stopCount = points.Count
    });
});

app.MapPost("/api/dsa/stops/autocomplete", (SnapshotSearchRequest req) =>
{
    if (req.Query.Length > 100 || req.Words.Count > 10000 || req.MaxResults < 1 || req.MaxResults > 20)
        return Results.BadRequest(new { detail = "Search exceeds limits." });

    var trie = new Trie();
    var bkTree = new BKTree();
    foreach (var word in req.Words)
    {
        trie.Insert(word);
        bkTree.Insert(word);
        // Also index bilingual ASCII segment (e.g. "Qainchi" for "Qainchi قینچی") so
        // fuzzy search still matches while strictly returning the unmodified original word.
        var asciiPart = new string(word.TakeWhile(c => c < 0x0600 && c != '\n').ToArray()).Trim();
        if (!string.IsNullOrWhiteSpace(asciiPart) && asciiPart.Length < word.Length)
            bkTree.InsertKey(asciiPart, word);
    }

    var prefixResults = trie.SearchPrefix(req.Query, req.MaxResults);
    if (prefixResults.Count >= 3 || prefixResults.Count == req.MaxResults)
    {
        return Results.Ok(new
        {
            suggestions = prefixResults.Select(r => r.Word),
            isFuzzyMatch = false,
            algorithmUsed = "Trie"
        });
    }

    var fuzzyResults = bkTree.Search(req.Query, maxDistance: 2, req.MaxResults);
    var combined = prefixResults
        .Concat(fuzzyResults)
        .DistinctBy(r => r.Word.ToLowerInvariant())
        .Take(req.MaxResults)
        .ToList();

    return Results.Ok(new
    {
        suggestions = combined.Select(r => r.Word),
        isFuzzyMatch = combined.Any(r => r.EditDistance > 0),
        algorithmUsed = combined.Any(r => r.EditDistance > 0) ? "Trie + BK-Tree" : "Trie"
    });
});

app.MapPost("/api/dsa/passes/verify", (SnapshotBloomRequest req) =>
{
    if (req.ActiveTokens.Count > 30000 || req.Token.Length > 2048 || req.ActiveTokens.Any(t => t.Length > 2048))
        return Results.BadRequest(new { detail = "Token snapshot exceeds limits." });
    var expected = Math.Max(100, req.ActiveTokens.Count);
    var bloom = new BloomFilter(expectedElements: expected, falsePositiveRate: 0.01);
    foreach (var token in req.ActiveTokens) bloom.Add(token);
    var maybe = bloom.MightContain(req.Token);
    return Results.Ok(new
    {
        mightBeValid = maybe,
        definitelyNotPresent = !maybe,
        requiresExactVerification = true,
        bitSize = bloom.BitSize,
        hashCount = bloom.HashCount,
        insertedCount = bloom.InsertedCount,
        theoreticalFalsePositiveRate = Math.Round(bloom.TheoreticalFalsePositiveRate(), 6)
    });
});

app.Run();
public partial class Program { }
