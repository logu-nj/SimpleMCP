using MCPServerTest.Models;
using MCPServerTest.Services;
using Microsoft.AspNetCore.Mvc;

namespace MCPServerTest.Controllers;

/// <summary>
/// REST API controller for todo CRUD operations.
/// Delegates all business logic to <see cref="ITodoService"/>.
/// </summary>
[ApiController]
[Route("api/[controller]")]
[Produces("application/json")]
public class TodosController : ControllerBase
{
    private readonly ITodoService _todoService;
    private readonly ILogger<TodosController> _logger;

    public TodosController(ITodoService todoService, ILogger<TodosController> logger)
    {
        _todoService = todoService;
        _logger      = logger;
    }

    // -----------------------------------------------------------------------
    // GET /api/todos
    // -----------------------------------------------------------------------

    /// <summary>Retrieves all todos.</summary>
    /// <response code="200">Returns the list of todos.</response>
    [HttpGet]
    [ProducesResponseType(typeof(IEnumerable<Todo>), StatusCodes.Status200OK)]
    public IActionResult GetAll()
    {
        _logger.LogInformation("Fetching all todos");
        var todos = _todoService.GetAll();
        return Ok(todos);
    }

    // -----------------------------------------------------------------------
    // GET /api/todos/{id}
    // -----------------------------------------------------------------------

    /// <summary>Retrieves a single todo by id.</summary>
    /// <response code="200">Todo found.</response>
    /// <response code="404">Todo not found.</response>
    [HttpGet("{id:int}")]
    [ProducesResponseType(typeof(Todo), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public IActionResult GetById(int id)
    {
        _logger.LogInformation("Fetching todo with id {Id}", id);

        var todo = _todoService.GetById(id);
        if (todo is null)
        {
            _logger.LogWarning("Todo {Id} not found", id);
            return NotFound(new { message = $"Todo with id {id} not found." });
        }

        return Ok(todo);
    }

    // -----------------------------------------------------------------------
    // POST /api/todos
    // -----------------------------------------------------------------------

    /// <summary>Creates a new todo.</summary>
    /// <response code="201">Todo created successfully.</response>
    /// <response code="400">Validation error.</response>
    [HttpPost]
    [ProducesResponseType(typeof(Todo), StatusCodes.Status201Created)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    public IActionResult Create([FromBody] CreateTodoRequest request)
    {
        if (!ModelState.IsValid)
            return BadRequest(ModelState);

        _logger.LogInformation("Creating todo: {Title}", request.Title);

        var created = _todoService.Create(request);
        return CreatedAtAction(nameof(GetById), new { id = created.Id }, created);
    }

    // -----------------------------------------------------------------------
    // PUT /api/todos/{id}
    // -----------------------------------------------------------------------

    /// <summary>Updates an existing todo.</summary>
    /// <response code="200">Todo updated successfully.</response>
    /// <response code="400">Validation error.</response>
    /// <response code="404">Todo not found.</response>
    [HttpPut("{id:int}")]
    [ProducesResponseType(typeof(Todo), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public IActionResult Update(int id, [FromBody] UpdateTodoRequest request)
    {
        if (!ModelState.IsValid)
            return BadRequest(ModelState);

        _logger.LogInformation("Updating todo {Id}", id);

        var updated = _todoService.Update(id, request);
        if (updated is null)
        {
            _logger.LogWarning("Todo {Id} not found for update", id);
            return NotFound(new { message = $"Todo with id {id} not found." });
        }

        return Ok(updated);
    }

    // -----------------------------------------------------------------------
    // DELETE /api/todos/{id}
    // -----------------------------------------------------------------------

    /// <summary>Deletes a todo by id.</summary>
    /// <response code="204">Todo deleted.</response>
    /// <response code="404">Todo not found.</response>
    [HttpDelete("{id:int}")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public IActionResult Delete(int id)
    {
        _logger.LogInformation("Deleting todo {Id}", id);

        var deleted = _todoService.Delete(id);
        if (!deleted)
        {
            _logger.LogWarning("Todo {Id} not found for deletion", id);
            return NotFound(new { message = $"Todo with id {id} not found." });
        }

        return NoContent();
    }
}
