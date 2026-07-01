using MCPServerTest.Models;

namespace MCPServerTest.Services;

/// <summary>
/// Contract for the in-memory product store.
/// Implemented as a singleton so the List persists for the application lifetime.
/// </summary>
public interface IProductService
{
    /// <summary>Returns all products.</summary>
    IEnumerable<Product> GetAll();

    /// <summary>Returns a single product, or <c>null</c> if not found.</summary>
    Product? GetById(int id);

    /// <summary>Creates a new product and returns the saved entity (with generated Id).</summary>
    Product Create(CreateProductRequest request);

    /// <summary>
    /// Updates an existing product.
    /// Returns the updated entity, or <c>null</c> if the id was not found.
    /// </summary>
    Product? Update(int id, UpdateProductRequest request);

    /// <summary>
    /// Deletes a product by id.
    /// Returns <c>true</c> on success, <c>false</c> if not found.
    /// </summary>
    bool Delete(int id);
}
