using MCPServerTest.Models;

namespace MCPServerTest.Services;

/// <summary>
/// Contract for the in-memory todo store.
/// Implemented as a singleton so the List persists for the application lifetime.
/// </summary>
public interface ITodoService
{
    /// <summary>Returns all todos.</summary>
    IEnumerable<Todo> GetAll();

    /// <summary>Returns a single todo, or <c>null</c> if not found.</summary>
    Todo? GetById(int id);

    /// <summary>Creates a new todo and returns the saved entity (with generated Id).</summary>
    Todo Create(CreateTodoRequest request);

    /// <summary>
    /// Updates an existing todo.
    /// Returns the updated entity, or <c>null</c> if the id was not found.
    /// </summary>
    Todo? Update(int id, UpdateTodoRequest request);

    /// <summary>
    /// Deletes a todo by id.
    /// Returns <c>true</c> on success, <c>false</c> if not found.
    /// </summary>
    bool Delete(int id);
}
