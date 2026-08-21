using System.ComponentModel;
using System.Text.Json;
using MCPServerTest.Models;
using MCPServerTest.Services;
using ModelContextProtocol.Server;

namespace MCPServerTest.Tools;

/// <summary>
/// MCP Tool definitions for todo CRUD.
///
/// The same <see cref="ITodoService"/> singleton is injected here, so
/// all changes made via MCP tools are immediately visible via REST and vice-versa.
///
/// Decorated with <see cref="McpServerToolTypeAttribute"/> so the MCP SDK
/// discovers and registers every public static method annotated with
/// <see cref="McpServerToolAttribute"/>.
///
/// Update/Delete overwrite or remove existing todo data (Destructive); Create
/// only adds a new row, so it isn't gated the same way.
/// </summary>
[McpServerToolType]
public sealed class TodoTools
{
    private static readonly JsonSerializerOptions _jsonOptions = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase
    };

    // -----------------------------------------------------------------------
    // list_todos
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "list_todos", ReadOnly = true, Idempotent = true)]
    [Description("Returns all todos in the in-memory store as a JSON array.")]
    public static string ListTodos(ITodoService todoService)
    {
        var todos = todoService.GetAll();
        return JsonSerializer.Serialize(todos, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // get_todo
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "get_todo", ReadOnly = true, Idempotent = true)]
    [Description("Returns a single todo by its integer id. Returns an error message if not found.")]
    public static string GetTodo(
        ITodoService todoService,
        [Description("The unique integer id of the todo to retrieve.")] int id)
    {
        var todo = todoService.GetById(id);
        if (todo is null)
            return JsonSerializer.Serialize(new { error = $"Todo with id {id} not found." }, _jsonOptions);

        return JsonSerializer.Serialize(todo, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // create_todo
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "create_todo", ReadOnly = false, Destructive = false, Idempotent = false)]
    [Description("Creates a new todo and returns the saved entity (with generated id).")]
    public static string CreateTodo(
        ITodoService todoService,
        [Description("Todo title.")] string title,
        [Description("Todo description.")] string description)
    {
        var request = new CreateTodoRequest
        {
            Title       = title,
            Description = description
        };

        var created = todoService.Create(request);
        return JsonSerializer.Serialize(created, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // update_todo
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "update_todo", ReadOnly = false, Destructive = true, Idempotent = true)]
    [Description("Updates an existing todo by id. Returns the updated entity, or an error if not found.")]
    public static string UpdateTodo(
        ITodoService todoService,
        [Description("Id of the todo to update.")] int id,
        [Description("New todo title.")] string title,
        [Description("New todo description.")] string description,
        [Description("Whether the todo is completed.")] bool isCompleted)
    {
        var request = new UpdateTodoRequest
        {
            Title       = title,
            Description = description,
            IsCompleted = isCompleted
        };

        var updated = todoService.Update(id, request);
        if (updated is null)
            return JsonSerializer.Serialize(new { error = $"Todo with id {id} not found." }, _jsonOptions);

        return JsonSerializer.Serialize(updated, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // delete_todo
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "delete_todo", ReadOnly = false, Destructive = true, Idempotent = true)]
    [Description("Deletes a todo by id. Returns a success or error message.")]
    public static string DeleteTodo(
        ITodoService todoService,
        [Description("Id of the todo to delete.")] int id)
    {
        var deleted = todoService.Delete(id);
        return deleted
            ? JsonSerializer.Serialize(new { success = true, message = $"Todo {id} deleted." }, _jsonOptions)
            : JsonSerializer.Serialize(new { success = false, error = $"Todo with id {id} not found." }, _jsonOptions);
    }
}
