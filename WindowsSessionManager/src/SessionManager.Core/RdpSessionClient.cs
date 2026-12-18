using System.Diagnostics;
using System.Net.Sockets;

namespace SessionManager.Core;

public interface IRdpSessionClient : IAsyncDisposable
{
    bool IsRunning { get; }
    Task StartAsync(WsmConfiguration configuration, CancellationToken cancellationToken);
    Task StopAsync(CancellationToken cancellationToken);
}

public sealed class MstscSessionClient : IRdpSessionClient
{
    private readonly object _sync = new();
    private Process? _process;

    public bool IsRunning
    {
        get { lock (_sync) { return _process is { HasExited: false }; } }
    }

    public Task StartAsync(WsmConfiguration configuration, CancellationToken cancellationToken)
    {
        if (IsRunning) return Task.CompletedTask;

        using var tcp = new TcpClient();
        try
        {
            tcp.Connect(configuration.Rdp.Host, configuration.Rdp.Port);
        }
        catch (Exception ex)
        {
            throw new InvalidOperationException($"RDP endpoint {configuration.Rdp.Host}:{configuration.Rdp.Port} is unavailable", ex);
        }

        var startInfo = new ProcessStartInfo
        {
            FileName = "mstsc.exe",
            Arguments = $"/v:{configuration.Rdp.Host}:{configuration.Rdp.Port}",
            UseShellExecute = true,
            WindowStyle = ProcessWindowStyle.Hidden
        };
        var process = Process.Start(startInfo) ?? throw new InvalidOperationException("Failed to start mstsc.exe");
        lock (_sync) _process = process;
        return Task.CompletedTask;
    }

    public Task StopAsync(CancellationToken cancellationToken)
    {
        lock (_sync)
        {
            if (_process is { HasExited: false })
            {
                _process.CloseMainWindow();
                if (!_process.WaitForExit(3000)) _process.Kill(entireProcessTree: true);
            }
            _process = null;
        }
        return Task.CompletedTask;
    }

    public ValueTask DisposeAsync() => new(StopAsync(CancellationToken.None));
}
