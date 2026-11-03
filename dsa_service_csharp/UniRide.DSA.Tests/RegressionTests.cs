using UniRide.DSA.Algorithms;
using Xunit;
namespace UniRide.DSA.Tests;
public class RegressionTests
{
    [Fact]
    public void AStarHandlesSchematicDistancesWithoutOverestimating()
    {
        var g=new RouteGraph();
        g.AddNode(1,0,0);g.AddNode(2,0,10);g.AddNode(3,0,.01);
        g.AddEdge(1,3,10);g.AddEdge(1,2,1);g.AddEdge(2,3,1);
        Assert.Equal(new[]{1,2,3},g.FindOptimalPathAStar(1,3).Path);
        Assert.Equal(g.FindShortestPathDijkstra(1,3).TotalDistanceKm,g.FindOptimalPathAStar(1,3).TotalDistanceKm);
    }
    [Fact]
    public void PhysicalDistanceIsSeparateFromCongestionTime()
    {
        var g=new RouteGraph();g.AddNode(1,0,0);g.AddNode(2,0,.01);g.AddEdge(1,2,5,3);
        var result=g.FindOptimalPathAStar(1,2);
        Assert.Equal(5,result.TotalDistanceKm);Assert.Equal(30,result.EstimatedMinutes);
        Assert.False(g.FindShortestPathDijkstra(999,999).Found);
    }
    [Fact]
    public void SpatialSearchHandlesPolesAndDateLine()
    {
        var points=new List<SpatialPoint>{
            new(){Id=1,Name="Across date line",Latitude=89,Longitude=-179.9},
            new(){Id=2,Name="Farther",Latitude=89,Longitude=170},
            new(){Id=3,Name="South",Latitude=87,Longitude=179.9},
            new(){Id=4,Name="West",Latitude=89,Longitude=160},
            new(){Id=5,Name="Middle",Latitude=89,Longitude=-1}};
        var tree=new KDTree();tree.Build(points);
        Assert.Equal(1,tree.FindNearest(89,179.9)!.Id);
        Assert.Equal(1,tree.FindKNearest(89,179.9,2)[0].Id);
        Assert.Contains(tree.RangeSearch(89,179.9,1),p=>p.Id==1);
        Assert.Empty(tree.FindKNearest(89,179.9,0));
    }
}

