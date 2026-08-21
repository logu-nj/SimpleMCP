using MCPServerTest.Services;
using MCPServerTest.Tools;

var builder = WebApplication.CreateBuilder(args);

// ---------------------------------------------------------------------------
// 1. Services – Dependency Injection
// ---------------------------------------------------------------------------

// In-memory product store registered as Singleton so the List persists
// for the entire application lifetime. Both the REST controller and the
// MCP tools inject the same IProductService instance.
builder.Services.AddSingleton<IProductService, ProductService>();

// In-memory todo store, same singleton pattern as IProductService.
builder.Services.AddSingleton<ITodoService, TodoService>();

// Web API controllers
builder.Services.AddControllers();

// OpenAPI / Swagger
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(options =>
{
    options.SwaggerDoc("v1", new()
    {
        Title       = "Product API",
        Version     = "v1",
        Description = "CRUD REST API + MCP tools backed by an in-memory List<Product> and List<Todo>."
    });

    // Include XML doc comments in Swagger UI
    var xmlFile = $"{System.Reflection.Assembly.GetExecutingAssembly().GetName().Name}.xml";
    var xmlPath = Path.Combine(AppContext.BaseDirectory, xmlFile);
    if (File.Exists(xmlPath))
        options.IncludeXmlComments(xmlPath);
});

// ---------------------------------------------------------------------------
// 2. MCP Server – SSE transport on the same HTTP server
// ---------------------------------------------------------------------------
// The MCP SDK picks up all classes annotated with [McpServerToolType] in the
// specified assembly and registers their [McpServerTool] methods as tools.
// IProductService is resolved from the ASP.NET Core DI container, so the
// MCP tools share the very same singleton as the REST controllers.
builder.Services
    .AddMcpServer()
    .WithHttpTransport()
    .WithToolsFromAssembly(typeof(ProductTools).Assembly);

// ---------------------------------------------------------------------------
// 3. Build the application
// ---------------------------------------------------------------------------

var app = builder.Build();

// ---------------------------------------------------------------------------
// 4. Middleware pipeline
// ---------------------------------------------------------------------------

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI(c =>
    {
        c.SwaggerEndpoint("/swagger/v1/swagger.json", "Product API v1");
        c.RoutePrefix = "swagger"; // http://localhost:{port}/swagger
    });
}

// NOTE: UseHttpsRedirection removed — MCP Inspector (and most MCP clients)
// connect over plain HTTP. A redirect would break the SSE stream.
// Re-enable this for production deployments behind a TLS terminator.
app.UseAuthorization();

// Map REST controllers
app.MapControllers();

// Map MCP SSE endpoint  →  http://localhost:{port}/mcp/v1
app.MapMcp("/mcp/v1");

// ---------------------------------------------------------------------------
// 5. Welcome message
// ---------------------------------------------------------------------------

app.Logger.LogInformation("==============================================");
app.Logger.LogInformation("  Product API + MCP Server started");
app.Logger.LogInformation("  REST  → http://localhost:{Port}/api/products", "5100");
app.Logger.LogInformation("  REST  → http://localhost:{Port}/api/todos",    "5100");
app.Logger.LogInformation("  MCP   → http://localhost:{Port}/mcp/v1",      "5100");
app.Logger.LogInformation("  Swagger → http://localhost:{Port}/swagger",    "5100");
app.Logger.LogInformation("==============================================");

app.Run();
