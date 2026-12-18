namespace SessionManager.Core;

public sealed class ProcessMonitor
{
    private readonly IRdpSessionClient _client;

    public ProcessMonitor(IRdpSessionClient client) => _client = client;

    public bool IsHealthy => _client.IsRunning;
}
