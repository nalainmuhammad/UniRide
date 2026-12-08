namespace UniRide.DSA.Algorithms;

/// <summary>
/// Burkhard-Keller Tree (BK-Tree) metric space index for fuzzy stop-name spell correction.
/// Uses Levenshtein edit distance, which satisfies the triangle inequality:
///     |d(node, query) - d(node, child)| <= maxDistance
/// allowing branches outside [d - maxDistance, d + maxDistance] to be pruned.
/// </summary>
public class BKTree
{
    private sealed class BKNode
    {
        public string Word { get; }
        public string Normalized { get; }
        public int Frequency { get; set; }
        public Dictionary<int, BKNode> Children { get; } = new();

        public BKNode(string word, string normalized, int frequency)
        {
            Word = word;
            Normalized = normalized;
            Frequency = frequency;
        }
    }

    private BKNode? _root;
    public int WordCount { get; private set; }

    /// <summary>Insert a stop name into the BK-Tree.</summary>
    public void Insert(string word, int frequency = 1) => InsertKey(word, word, frequency);

    /// <summary>
    /// Insert an index key into the BK-Tree while always returning the exact verbatim displayWord.
    /// Useful for bilingual/multiline UET stop names without altering or translating the stored label.
    /// </summary>
    public void InsertKey(string key, string displayWord, int frequency = 1)
    {
        if (string.IsNullOrWhiteSpace(key) || string.IsNullOrWhiteSpace(displayWord)) return;

        var normalized = key.Trim().ToLowerInvariant();

        if (_root == null)
        {
            _root = new BKNode(displayWord, normalized, frequency);
            WordCount = 1;
            return;
        }

        var current = _root;
        while (true)
        {
            int dist = Trie.LevenshteinDistance(normalized, current.Normalized);
            if (dist == 0)
            {
                current.Frequency = Math.Max(current.Frequency, frequency);
                return;
            }

            if (!current.Children.TryGetValue(dist, out var child))
            {
                current.Children[dist] = new BKNode(displayWord, normalized, frequency);
                WordCount++;
                return;
            }

            current = child;
        }
    }

    /// <summary>
    /// Search for all indexed stop names within maxDistance Levenshtein edits of query.
    /// </summary>
    public List<AutocompleteResult> Search(string query, int maxDistance = 2, int maxResults = 10)
    {
        if (_root == null || string.IsNullOrWhiteSpace(query) || maxDistance < 0 || maxResults <= 0)
            return new List<AutocompleteResult>();

        var normalized = query.Trim().ToLowerInvariant();
        var results = new List<AutocompleteResult>();
        var stack = new Stack<BKNode>();
        stack.Push(_root);

        while (stack.Count > 0)
        {
            var node = stack.Pop();
            int dist = Trie.LevenshteinDistance(normalized, node.Normalized);

            if (dist <= maxDistance)
                results.Add(new AutocompleteResult(node.Word, node.Frequency, dist));

            int low = dist - maxDistance;
            int high = dist + maxDistance;
            foreach (var (edgeDist, child) in node.Children)
            {
                if (edgeDist >= low && edgeDist <= high)
                    stack.Push(child);
            }
        }

        return results
            .OrderBy(r => r.EditDistance)
            .ThenByDescending(r => r.Frequency)
            .ThenBy(r => r.Word.Length)
            .ThenBy(r => r.Word, StringComparer.OrdinalIgnoreCase)
            .Take(maxResults)
            .ToList();
    }
}

