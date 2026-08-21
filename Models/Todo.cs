namespace MCPServerTest.Models;

// ---------------------------------------------------------------------------
// Domain entity
// ---------------------------------------------------------------------------

/// <summary>Represents a todo item stored in the in-memory list.</summary>
public class Todo
{
    public int      Id          { get; set; }
    public string   Title       { get; set; } = string.Empty;
    public string   Description { get; set; } = string.Empty;
    public bool     IsCompleted { get; set; }
    public DateTime CreatedAt   { get; set; }
    public DateTime? UpdatedAt  { get; set; }
}

// ---------------------------------------------------------------------------
// Request DTOs
// ---------------------------------------------------------------------------

/// <summary>Payload for creating a new todo.</summary>
public class CreateTodoRequest
{
    public string Title       { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
}

/// <summary>Payload for updating an existing todo.</summary>
public class UpdateTodoRequest
{
    public string Title       { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
    public bool   IsCompleted { get; set; }
}
