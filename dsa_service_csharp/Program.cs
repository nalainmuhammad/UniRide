using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Security.Cryptography.X509Certificates;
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

// Every request owns its algorithm instance. Transactional state stays in Django.
app.MapPost("/api/dsa/route/optimize", (SnapshotRouteRequest req) =>
{
    if (req.Nodes.Count > 10000 || req.Edges.Count > 50000) return Results.BadRequest(new { detail = "Graph too large." });
    var graph = new RouteGraph();
    foreach (var n in req.Nodes) graph.AddNode(n.Id, n.Latitude, n.Longitude);
    var ids = req.Nodes.Select(n => n.Id).ToHashSet();
    if (ids.Count != req.Nodes.Count || req.Nodes.Any(n => !double.IsFinite(n.Latitude) || !double.IsFinite(n.Longitude) || Math.Abs(n.Latitude) > 90 || Math.Abs(n.Longitude) > 180)
        || req.Algorithm is not ("astar" or "dijkstra"))
        return Results.BadRequest(new { detail = "Invalid graph nodes or algorithm." });
    foreach (var e in req.Edges)
    {
        if (!ids.Contains(e.From) || !ids.Contains(e.To) || !double.IsFinite(e.DistanceKm) || e.DistanceKm < 0 || !double.IsFinite(e.CongestionFactor) || e.CongestionFactor < 1)
            return Results.BadRequest(new { detail = "Invalid graph edge." });
        graph.AddEdge(e.From, e.To, e.DistanceKm, e.CongestionFactor);
    }
    var timer = Stopwatch.StartNew();
    var result = req.Algorithm == "dijkstra" ? graph.FindShortestPathDijkstra(req.StartNode, req.GoalNode) : graph.FindOptimalPathAStar(req.StartNode, req.GoalNode);
    return Results.Ok(new { result.Path, result.TotalDistanceKm, result.EstimatedMinutes, result.Found, algorithmUsed = req.Algorithm, executionTimeMs = timer.Elapsed.TotalMilliseconds });
});

app.MapPost("/api/dsa/seats/allocate", (SnapshotAllocationRequest req) =>
{
    if (req.Buses.Count > 10000 || req.Students.Count > 30000 || req.Buses.Any(b => b.Capacity < 0 || b.Capacity > 200)
        || req.Buses.Select(b => b.BusId).Distinct().Count() != req.Buses.Count
        || req.Students.Select(s => s.StudentId).Distinct().Count() != req.Students.Count)
        return Results.BadRequest(new { detail = "Invalid allocation snapshot." });
    var tree = new AVLTree<(int, int), CapacityCandidate>();
    foreach (var b in req.Buses) tree.Insert((b.Capacity, -b.BusId), b);
    var assigned = new List<object>();
    var unallocated = new List<int>();
    foreach (var s in req.Students)
    {
        var bus = tree.GetMax();
        if (bus is null || bus.Capacity <= 0) { unallocated.Add(s.StudentId); continue; }
        tree.Delete((bus.Capacity, -bus.BusId));
        assigned.Add(new { studentId = s.StudentId, busId = bus.BusId });
        var updated = bus with { Capacity = bus.Capacity - 1 };
        tree.Insert((updated.Capacity, -updated.BusId), updated);
    }
    return Results.Ok(new { assignments = assigned, unallocatedStudents = unallocated, algorithm = "AVL" });
});

app.MapPost("/api/dsa/waitlist/order", (List<WaitlistEntryDTO> entries) =>
{
    var heap = new MaxHeap<WaitlistEntry>();
    foreach (var e in entries)
        heap.Insert(new WaitlistEntry { StudentId = e.StudentId, BusId = e.BusId, PriorityScore = e.PriorityScore, RequestedAt = e.RequestedAt });
    var ordered = new List<int>();
    while (!heap.IsEmpty) ordered.Add(heap.ExtractMax().StudentId);
    return Results.Ok(new { studentIds = ordered, algorithm = "MaxHeap" });
});

app.MapPost("/api/dsa/stops/nearest", (SnapshotNearestRequest req) =>
{
    if (req.K < 1 || req.K > 20 || req.Stops.Count > 10000 || Math.Abs(req.Latitude) > 90 || Math.Abs(req.Longitude) > 180)
        return Results.BadRequest(new { detail = "Invalid coordinates or limit." });
    var tree = new KDTree();
    tree.Build(req.Stops.Select(s => new SpatialPoint { Id = s.Id, Name = s.Name, Latitude = s.Latitude, Longitude = s.Longitude }).ToList());
    return Results.Ok(new { nearestStops = tree.FindKNearest(req.Latitude, req.Longitude, req.K).Select(s => new { s.Id, s.Name, s.Latitude, s.Longitude, distanceKm = s.DistanceTo }) });
});

app.MapPost("/api/dsa/stops/autocomplete", (SnapshotSearchRequest req) =>
{
    if (req.Query.Length > 100 || req.Words.Count > 10000 || req.MaxResults < 1 || req.MaxResults > 20)
        return Results.BadRequest(new { detail = "Search exceeds limits." });
    var trie = new Trie();
    foreach (var word in req.Words) trie.Insert(word);
    var results = trie.SmartSearch(req.Query, req.MaxResults);
    return Results.Ok(new { suggestions = results.Select(r => r.Word), isFuzzyMatch = results.Any(r => r.EditDistance > 0) });
});

app.MapPost("/api/dsa/passes/verify", (SnapshotBloomRequest req) =>
{
    if (req.ActiveTokens.Count > 30000 || req.Token.Length > 2048 || req.ActiveTokens.Any(t => t.Length > 2048))
        return Results.BadRequest(new { detail = "Token snapshot exceeds limits." });
    var bloom = new BloomFilter();
    foreach (var token in req.ActiveTokens) bloom.Add(token);
    var maybe = bloom.MightContain(req.Token);
    return Results.Ok(new { mightBeValid = maybe, definitelyNotPresent = !maybe, requiresExactVerification = true });
});

app.MapPost("/api/dsa/schedule/evolve", (SnapshotEvolveRequest req) =>
{
    if (req.Stops.Count < 2 || req.Stops.Count > 100 || req.Stops.Select(s => s.Id).Distinct().Count() != req.Stops.Count || req.Generations < 1 || req.Generations > 300 || req.PopulationSize < 4 || req.PopulationSize > 200 || req.MutationRate < 0 || req.MutationRate > 1)
        return Results.BadRequest(new { detail = "Invalid scheduler parameters." });
    var byId = req.Stops.ToDictionary(s => s.Id);
    double Distance(int a, int b)
    {
        var p = byId[a]; var q = byId[b];
        var dlat = (q.Latitude - p.Latitude) * Math.PI / 180;
        var dlon = (q.Longitude - p.Longitude) * Math.PI / 180;
        var h = Math.Pow(Math.Sin(dlat / 2), 2) + Math.Cos(p.Latitude * Math.PI / 180) * Math.Cos(q.Latitude * Math.PI / 180) * Math.Pow(Math.Sin(dlon / 2), 2);
        return 12742 * Math.Asin(Math.Min(1, Math.Sqrt(h)));
    }
    double Fitness(int[] seq) => -Enumerable.Range(0, seq.Length - 1).Sum(i => Distance(seq[i], seq[i + 1]));
    var result = new GeneticScheduler(req.PopulationSize, req.MutationRate, seed: 42).Evolve(req.Stops.Select(s => s.Id).ToArray(), Fitness, req.Generations);
    return Results.Ok(new { result.OptimalSequence, distanceKm = -result.BestFitness, result.EvolutionHistory, algorithm = "Genetic stop-order optimization" });
});
app.Run();
public partial class Program { }

