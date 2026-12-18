using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using SessionManager.Core;

if (!OperatingSystem.IsWindows())
{
    Console.Error.WriteLine("Windows Session Manager can run only on Windows.");
    return 1;
}

var json = args.Contains("--json", StringComparer.OrdinalIgnoreCase);
var command = args.FirstOrDefault(a => !a.StartsWith("--", StringComparison.Ordinal))?.ToLowerInvariant();
var config = new WsmConfiguration();
var discovery = new SessionDiscovery();
var credentials = new CredentialManager();

switch (command)
{
    case "configure":
        return Configure(credentials);
    case "install":
        return Install();
    case "uninstall":
        return await UninstallAsync();
    case "start":
        return RunSc("start");
    case "stop":
        return RunSc("stop");
    case "reconnect":
        return await ReconnectAsync(config, discovery);
    case "status":
        return await StatusAsync(config, discovery, credentials, json);
    case "diagnose":
        return await DiagnoseAsync(config, discovery, credentials, json);
    default:
        Console.WriteLine("""
WSM.exe commands:
  install
  configure
  start
  stop
  status [--json]
  diagnose [--json]
  reconnect
  uninstall
""");
        return command is null ? 0 : 2;
}

static int Configure(CredentialManager credentials)
{
    Console.Write("Automation domain (use . for local): ");
    var domain = Console.ReadLine()?.Trim();
    domain = string.IsNullOrWhiteSpace(domain) ? "." : domain;
    Console.Write("Automation username: ");
    var username = Console.ReadLine()?.Trim();
    if (string.IsNullOrWhiteSpace(username))
    {
        Console.Error.WriteLine("Automation username is required.");
        return 2;
    }

    Console.Write("Automation password: ");
    var password = ReadPassword();
    if (password.Length == 0)
    {
        Console.Error.WriteLine("Password is required.");
        return 2;
    }

    var qualifiedName = domain == "." ? $".\\{username}" : $"{domain}\\{username}";
    credentials.Write("127.0.0.2", qualifiedName, password);
    Console.WriteLine($"Stored RDP credential for {qualifiedName} in Windows Credential Manager.");
    return 0;
}

static string ReadPassword()
{
    var value = new StringBuilder();
    while (true)
    {
        var key = Console.ReadKey(intercept: true);
        if (key.Key == ConsoleKey.Enter) break;
        if (key.Key == ConsoleKey.Backspace && value.Length > 0)
        {
            value.Length--;
            continue;
        }
        if (!char.IsControl(key.KeyChar)) value.Append(key.KeyChar);
    }
    Console.WriteLine();
    return value.ToString();
}

static int Install()
{
    var serviceSource = Path.Combine(AppContext.BaseDirectory, "SessionManager.Service.exe");
    if (!File.Exists(serviceSource))
    {
        Console.Error.WriteLine($"Service executable not found: {serviceSource}");
        return 2;
    }

    var installDir = @"C:\Program Files\WindowsSessionManager";
    Directory.CreateDirectory(installDir);
    foreach (var file in Directory.GetFiles(AppContext.BaseDirectory))
    {
        var extension = Path.GetExtension(file);
        if (extension.Equals(".exe", StringComparison.OrdinalIgnoreCase)
            || extension.Equals(".dll", StringComparison.OrdinalIgnoreCase)
            || extension.Equals(".json", StringComparison.OrdinalIgnoreCase))
            File.Copy(file, Path.Combine(installDir, Path.GetFileName(file)), overwrite: true);
    }

    var binary = Path.Combine(installDir, "SessionManager.Service.exe");
    RunScRaw($"create WindowsSessionManager binPath= \"\\\"{binary}\\\"\" start= auto obj= LocalSystem");
    RunScRaw("failure WindowsSessionManager reset= 86400 actions= restart/15000/restart/30000/restart/60000");
    Console.WriteLine("WindowsSessionManager service installed.");
    return 0;
}

static async Task<int> UninstallAsync()
{
    Console.Write("Uninstall Windows Session Manager and delete its credential? (yes/no): ");
    if (!string.Equals(Console.ReadLine()?.Trim(), "yes", StringComparison.OrdinalIgnoreCase))
    {
        Console.WriteLine("Uninstall cancelled.");
        return 0;
    }
    RunScRaw("stop WindowsSessionManager");
    RunScRaw("delete WindowsSessionManager");
    new CredentialManager().Delete("127.0.0.2");
    await Task.CompletedTask;
    Console.WriteLine("Windows Session Manager removed.");
    return 0;
}

static async Task<int> ReconnectAsync(WsmConfiguration config, SessionDiscovery discovery)
{
    var controller = new SessionController(discovery, new MstscSessionClient());
    var status = await controller.EnsureSessionAsync(config, CancellationToken.None);
    Console.WriteLine(JsonSerializer.Serialize(status, StatusJsonOptions(true)));
    return status.State == WsmSessionState.Active ? 0 : 3;
}

static async Task<int> StatusAsync(WsmConfiguration config, SessionDiscovery discovery, CredentialManager credentials, bool json)
{
    var status = new SessionController(discovery, new MstscSessionClient()).GetStatus(config);
    if (json)
        Console.WriteLine(JsonSerializer.Serialize(status, StatusJsonOptions(false)));
    else
        Console.WriteLine($"State: {status.State}\nSession ID: {status.SessionId?.ToString() ?? "none"}\nAccount: {status.Account ?? "unknown"}\nCredential: {(credentials.Exists(config.Rdp.Host) ? "available" : "missing")}");
    return status.State == WsmSessionState.Active ? 0 : 3;
}

static JsonSerializerOptions StatusJsonOptions(bool indented)
{
    var options = new JsonSerializerOptions { WriteIndented = indented };
    options.Converters.Add(new JsonStringEnumConverter());
    return options;
}

static async Task<int> DiagnoseAsync(WsmConfiguration config, SessionDiscovery discovery, CredentialManager credentials, bool json)
{
    var result = await new SessionDiagnostics(discovery, credentials).DiagnoseAsync(config);
    Console.WriteLine(JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = json }));
    return 0;
}

static int RunSc(string action) => RunScRaw($"{action} WindowsSessionManager");

static int RunScRaw(string arguments)
{
    var process = Process.Start(new ProcessStartInfo
    {
        FileName = "sc.exe",
        Arguments = arguments,
        UseShellExecute = false
    });
    process?.WaitForExit();
    return process?.ExitCode ?? 1;
}
