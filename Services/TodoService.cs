using MCPServerTest.Models;

namespace MCPServerTest.Services;

/// <summary>
/// Thread-safe, singleton in-memory todo store backed by a <see cref="List{T}"/>.
/// A <c>lock</c> guard serialises writes so concurrent API calls don't corrupt the list.
/// </summary>
public sealed class TodoService : ITodoService
{
    // -----------------------------------------------------------------------
    // In-memory store
    // -----------------------------------------------------------------------

    private readonly List<Todo> _store = [];
    private readonly object     _lock  = new();
    private int                 _nextId = 1;

    // -----------------------------------------------------------------------
    // Constructor – seed with sample data
    // -----------------------------------------------------------------------

    public TodoService()
    {
        SeedData();
    }

    // -----------------------------------------------------------------------
    // CRUD operations
    // -----------------------------------------------------------------------

    /// <inheritdoc/>
    public IEnumerable<Todo> GetAll()
    {
        lock (_lock)
        {
            // Return a snapshot so callers can't mutate the internal list.
            return [.. _store];
        }
    }

    /// <inheritdoc/>
    public Todo? GetById(int id)
    {
        lock (_lock)
        {
            return _store.FirstOrDefault(t => t.Id == id);
        }
    }

    /// <inheritdoc/>
    public Todo Create(CreateTodoRequest request)
    {
        var todo = new Todo
        {
            Id          = _nextId,
            Title       = request.Title,
            Description = request.Description,
            IsCompleted = false,
            CreatedAt   = DateTime.UtcNow
        };

        lock (_lock)
        {
            _store.Add(todo);
            _nextId++;
        }

        return todo;
    }

    /// <inheritdoc/>
    public Todo? Update(int id, UpdateTodoRequest request)
    {
        lock (_lock)
        {
            var existing = _store.FirstOrDefault(t => t.Id == id);
            if (existing is null) return null;

            existing.Title       = request.Title;
            existing.Description = request.Description;
            existing.IsCompleted = request.IsCompleted;
            existing.UpdatedAt   = DateTime.UtcNow;

            return existing;
        }
    }

    /// <inheritdoc/>
    public bool Delete(int id)
    {
        lock (_lock)
        {
            var existing = _store.FirstOrDefault(t => t.Id == id);
            if (existing is null) return false;

            _store.Remove(existing);
            return true;
        }
    }

    // -----------------------------------------------------------------------
    // Seed helper
    // -----------------------------------------------------------------------

    private void SeedData()
    {
        var seeds = new List<CreateTodoRequest>
        {
            new() { Title = "Set up project repo",       Description = "Initialize git and push the first commit" },
            new() { Title = "Write API documentation",   Description = "Document all REST endpoints in Swagger" },
            new() { Title = "Add unit tests",             Description = "Cover the service layer with unit tests" },
        };

        foreach (var seed in seeds)
        {
            Create(seed);
        }
    }
}
