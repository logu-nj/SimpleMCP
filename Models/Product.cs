namespace MCPServerTest.Models;

// ---------------------------------------------------------------------------
// Domain entity
// ---------------------------------------------------------------------------

/// <summary>Represents a product stored in the in-memory list.</summary>
public class Product
{
    public int      Id          { get; set; }
    public string   Name        { get; set; } = string.Empty;
    public string   Description { get; set; } = string.Empty;
    public decimal  Price       { get; set; }
    public int      Stock       { get; set; }
    public DateTime CreatedAt   { get; set; }
    public DateTime? UpdatedAt  { get; set; }
}

// ---------------------------------------------------------------------------
// Request DTOs
// ---------------------------------------------------------------------------

/// <summary>Payload for creating a new product.</summary>
public class CreateProductRequest
{
    public string  Name        { get; set; } = string.Empty;
    public string  Description { get; set; } = string.Empty;
    public decimal Price       { get; set; }
    public int     Stock       { get; set; }
}

/// <summary>Payload for updating an existing product.</summary>
public class UpdateProductRequest
{
    public string  Name        { get; set; } = string.Empty;
    public string  Description { get; set; } = string.Empty;
    public decimal Price       { get; set; }
    public int     Stock       { get; set; }
}
