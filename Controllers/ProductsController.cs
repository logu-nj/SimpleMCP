using MCPServerTest.Models;
using MCPServerTest.Services;
using Microsoft.AspNetCore.Mvc;

namespace MCPServerTest.Controllers;

/// <summary>
/// REST API controller for product CRUD operations.
/// Delegates all business logic to <see cref="IProductService"/>.
/// </summary>
[ApiController]
[Route("api/[controller]")]
[Produces("application/json")]
public class ProductsController : ControllerBase
{
    private readonly IProductService _productService;
    private readonly ILogger<ProductsController> _logger;

    public ProductsController(IProductService productService, ILogger<ProductsController> logger)
    {
        _productService = productService;
        _logger         = logger;
    }

    // -----------------------------------------------------------------------
    // GET /api/products
    // -----------------------------------------------------------------------

    /// <summary>Retrieves all products.</summary>
    /// <response code="200">Returns the list of products.</response>
    [HttpGet]
    [ProducesResponseType(typeof(IEnumerable<Product>), StatusCodes.Status200OK)]
    public IActionResult GetAll()
    {
        _logger.LogInformation("Fetching all products");
        var products = _productService.GetAll();
        return Ok(products);
    }

    // -----------------------------------------------------------------------
    // GET /api/products/{id}
    // -----------------------------------------------------------------------

    /// <summary>Retrieves a single product by id.</summary>
    /// <response code="200">Product found.</response>
    /// <response code="404">Product not found.</response>
    [HttpGet("{id:int}")]
    [ProducesResponseType(typeof(Product), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public IActionResult GetById(int id)
    {
        _logger.LogInformation("Fetching product with id {Id}", id);

        var product = _productService.GetById(id);
        if (product is null)
        {
            _logger.LogWarning("Product {Id} not found", id);
            return NotFound(new { message = $"Product with id {id} not found." });
        }

        return Ok(product);
    }

    // -----------------------------------------------------------------------
    // POST /api/products
    // -----------------------------------------------------------------------

    /// <summary>Creates a new product.</summary>
    /// <response code="201">Product created successfully.</response>
    /// <response code="400">Validation error.</response>
    [HttpPost]
    [ProducesResponseType(typeof(Product), StatusCodes.Status201Created)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    public IActionResult Create([FromBody] CreateProductRequest request)
    {
        if (!ModelState.IsValid)
            return BadRequest(ModelState);

        _logger.LogInformation("Creating product: {Name}", request.Name);

        var created = _productService.Create(request);
        return CreatedAtAction(nameof(GetById), new { id = created.Id }, created);
    }

    // -----------------------------------------------------------------------
    // PUT /api/products/{id}
    // -----------------------------------------------------------------------

    /// <summary>Updates an existing product.</summary>
    /// <response code="200">Product updated successfully.</response>
    /// <response code="400">Validation error.</response>
    /// <response code="404">Product not found.</response>
    [HttpPut("{id:int}")]
    [ProducesResponseType(typeof(Product), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public IActionResult Update(int id, [FromBody] UpdateProductRequest request)
    {
        if (!ModelState.IsValid)
            return BadRequest(ModelState);

        _logger.LogInformation("Updating product {Id}", id);

        var updated = _productService.Update(id, request);
        if (updated is null)
        {
            _logger.LogWarning("Product {Id} not found for update", id);
            return NotFound(new { message = $"Product with id {id} not found." });
        }

        return Ok(updated);
    }

    // -----------------------------------------------------------------------
    // DELETE /api/products/{id}
    // -----------------------------------------------------------------------

    /// <summary>Deletes a product by id.</summary>
    /// <response code="204">Product deleted.</response>
    /// <response code="404">Product not found.</response>
    [HttpDelete("{id:int}")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public IActionResult Delete(int id)
    {
        _logger.LogInformation("Deleting product {Id}", id);

        var deleted = _productService.Delete(id);
        if (!deleted)
        {
            _logger.LogWarning("Product {Id} not found for deletion", id);
            return NotFound(new { message = $"Product with id {id} not found." });
        }

        return NoContent();
    }
}
