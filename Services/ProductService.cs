using MCPServerTest.Models;

namespace MCPServerTest.Services;

/// <summary>
/// Thread-safe, singleton in-memory product store backed by a <see cref="List{T}"/>.
/// A <c>lock</c> guard serialises writes so concurrent API calls don't corrupt the list.
/// </summary>
public sealed class ProductService : IProductService
{
    // -----------------------------------------------------------------------
    // In-memory store
    // -----------------------------------------------------------------------

    private readonly List<Product> _store = [];
    private readonly object        _lock  = new();
    private int                    _nextId = 1;

    // -----------------------------------------------------------------------
    // Constructor – seed with sample data
    // -----------------------------------------------------------------------

    public ProductService()
    {
        SeedData();
    }

    // -----------------------------------------------------------------------
    // CRUD operations
    // -----------------------------------------------------------------------

    /// <inheritdoc/>
    public IEnumerable<Product> GetAll()
    {
        lock (_lock)
        {
            // Return a snapshot so callers can't mutate the internal list.
            return [.. _store];
        }
    }

    /// <inheritdoc/>
    public Product? GetById(int id)
    {
        lock (_lock)
        {
            return _store.FirstOrDefault(p => p.Id == id);
        }
    }

    /// <inheritdoc/>
    public Product Create(CreateProductRequest request)
    {
        var product = new Product
        {
            Id          = _nextId,
            Name        = request.Name,
            Description = request.Description,
            Price       = request.Price,
            Stock       = request.Stock,
            CreatedAt   = DateTime.UtcNow
        };

        lock (_lock)
        {
            _store.Add(product);
            _nextId++;
        }

        return product;
    }

    /// <inheritdoc/>
    public Product? Update(int id, UpdateProductRequest request)
    {
        lock (_lock)
        {
            var existing = _store.FirstOrDefault(p => p.Id == id);
            if (existing is null) return null;

            existing.Name        = request.Name;
            existing.Description = request.Description;
            existing.Price       = request.Price;
            existing.Stock       = request.Stock;
            existing.UpdatedAt   = DateTime.UtcNow;

            return existing;
        }
    }

    /// <inheritdoc/>
    public bool Delete(int id)
    {
        lock (_lock)
        {
            var existing = _store.FirstOrDefault(p => p.Id == id);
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
        var seeds = new List<CreateProductRequest>
        {
            new() { Name = "Laptop Pro 15",      Description = "High-performance laptop",   Price = 1299.99m, Stock = 25  },
            new() { Name = "Wireless Mouse",     Description = "Ergonomic wireless mouse",  Price =   29.99m, Stock = 150 },
            new() { Name = "Mechanical Keyboard",Description = "RGB mechanical keyboard",   Price =   89.99m, Stock =  60 },
            new() { Name = "USB-C Hub",          Description = "7-in-1 USB-C hub",          Price =   49.99m, Stock = 200 },
            new() { Name = "4K Monitor",         Description = "27-inch 4K IPS display",    Price =  449.99m, Stock =  30 },
        };

        foreach (var seed in seeds)
        {
            Create(seed);
        }
    }
}
