using System.ComponentModel;
using System.Text.Json;
using MCPServerTest.Models;
using MCPServerTest.Services;
using ModelContextProtocol.Server;

namespace MCPServerTest.Tools;

/// <summary>
/// MCP Tool definitions for product CRUD.
///
/// The same <see cref="IProductService"/> singleton is injected here, so
/// all changes made via MCP tools are immediately visible via REST and vice-versa.
///
/// Decorated with <see cref="McpServerToolTypeAttribute"/> so the MCP SDK
/// discovers and registers every public static method annotated with
/// <see cref="McpServerToolAttribute"/>.
///
/// ReadOnly/Destructive/Idempotent below are the standard MCP tool annotations
/// (spec: "annotations.readOnlyHint/destructiveHint/idempotentHint"). Consuming
/// agents built on langchain_mcp_adapters get these back verbatim in the
/// LangChain tool's `metadata` dict (langchain_mcp_adapters/tools.py merges
/// `tool.annotations.model_dump()` in) — py-agents-worker's tool-confirmation
/// gate reads `metadata["destructiveHint"]` to decide which calls need a human
/// approval step before executing, so this is live policy, not just documentation.
/// Update/Delete overwrite or remove existing product data (Destructive); Create
/// only adds a new row, so it isn't gated the same way.
/// </summary>
[McpServerToolType]
public sealed class ProductTools
{
    private static readonly JsonSerializerOptions _jsonOptions = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase
    };

    // -----------------------------------------------------------------------
    // list_products
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "list_products", ReadOnly = true, Idempotent = true)]
    [Description("Returns all products in the in-memory store as a JSON array.")]
    public static string ListProducts(IProductService productService)
    {
        var products = productService.GetAll();
        return JsonSerializer.Serialize(products, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // get_product
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "get_product", ReadOnly = true, Idempotent = true)]
    [Description("Returns a single product by its integer id. Returns an error message if not found.")]
    public static string GetProduct(
        IProductService productService,
        [Description("The unique integer id of the product to retrieve.")] int id)
    {
        var product = productService.GetById(id);
        if (product is null)
            return JsonSerializer.Serialize(new { error = $"Product with id {id} not found." }, _jsonOptions);

        return JsonSerializer.Serialize(product, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // create_product
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "create_product", ReadOnly = false, Destructive = false, Idempotent = false)]
    [Description("Creates a new product and returns the saved entity (with generated id).")]
    public static string CreateProduct(
        IProductService productService,
        [Description("Product name.")] string name,
        [Description("Product description.")] string description,
        [Description("Product price (decimal).")] decimal price,
        [Description("Available stock quantity.")] int stock)
    {
        var request = new CreateProductRequest
        {
            Name        = name,
            Description = description,
            Price       = price,
            Stock       = stock
        };

        var created = productService.Create(request);
        return JsonSerializer.Serialize(created, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // update_product
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "update_product", ReadOnly = false, Destructive = true, Idempotent = true)]
    [Description("Updates an existing product by id. Returns the updated entity, or an error if not found.")]
    public static string UpdateProduct(
        IProductService productService,
        [Description("Id of the product to update.")] int id,
        [Description("New product name.")] string name,
        [Description("New product description.")] string description,
        [Description("New product price (decimal).")] decimal price,
        [Description("New available stock quantity.")] int stock)
    {
        var request = new UpdateProductRequest
        {
            Name        = name,
            Description = description,
            Price       = price,
            Stock       = stock
        };

        var updated = productService.Update(id, request);
        if (updated is null)
            return JsonSerializer.Serialize(new { error = $"Product with id {id} not found." }, _jsonOptions);

        return JsonSerializer.Serialize(updated, _jsonOptions);
    }

    // -----------------------------------------------------------------------
    // delete_product
    // -----------------------------------------------------------------------

    [McpServerTool(Name = "delete_product", ReadOnly = false, Destructive = true, Idempotent = true)]
    [Description("Deletes a product by id. Returns a success or error message.")]
    public static string DeleteProduct(
        IProductService productService,
        [Description("Id of the product to delete.")] int id)
    {
        var deleted = productService.Delete(id);
        return deleted
            ? JsonSerializer.Serialize(new { success = true, message = $"Product {id} deleted." }, _jsonOptions)
            : JsonSerializer.Serialize(new { success = false, error = $"Product with id {id} not found." }, _jsonOptions);
    }
}
