using Serilog;
using SessionManager.Core;
using SessionManager.Service;

var builder = Host.CreateApplicationBuilder(args);
builder.Services.AddWindowsService(options => options.ServiceName = "WindowsSessionManager");

Log.Logger = new LoggerConfiguration()
    .MinimumLevel.Information()
    .Enrich.FromLogContext()
    .WriteTo.File(@"C:\ProgramData\WindowsSessionManager\Logs\wsm-.log",
        rollingInterval: RollingInterval.Day,
        retainedFileCountLimit: 30)
    .WriteTo.EventLog("WindowsSessionManager", manageEventSource: true)
    .CreateLogger();

builder.Services.AddSingleton<SessionDiscovery>();
builder.Services.AddSingleton<CredentialManager>();
builder.Services.AddSingleton<IRdpSessionClient, MstscSessionClient>();
builder.Services.AddSingleton<SessionController>();
builder.Services.AddHostedService<Worker>();
builder.Logging.ClearProviders();
builder.Services.AddSerilog();

var host = builder.Build();
await host.RunAsync();
