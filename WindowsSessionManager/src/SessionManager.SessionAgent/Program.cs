using System.Diagnostics;
using System.Security.Principal;
using System.Text.Json;
using SessionManager.Core;

var status = new SessionStatus
{
    State = WsmSessionState.Active,
    SessionId = (uint)Process.GetCurrentProcess().SessionId,
    Account = WindowsIdentity.GetCurrent().Name,
    WindowStation = Environment.GetEnvironmentVariable("Winsta"),
    RdpClientRunning = true,
    UpdatedAt = DateTimeOffset.Now
};

try
{
    await new WsmNamedPipeClient().SendAsync("WindowsSessionManager.Agent", status, CancellationToken.None);
    Console.WriteLine(JsonSerializer.Serialize(status));
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex.Message);
    return 1;
}
