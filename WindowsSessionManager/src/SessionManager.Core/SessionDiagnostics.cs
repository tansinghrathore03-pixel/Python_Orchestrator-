using System.Net.Sockets;

namespace SessionManager.Core;

public sealed class SessionDiagnostics
{
    private readonly SessionDiscovery _discovery;
    private readonly CredentialManager _credentials;

    public SessionDiagnostics(SessionDiscovery discovery, CredentialManager credentials)
    {
        _discovery = discovery;
        _credentials = credentials;
    }

    public async Task<Dictionary<string, object?>> DiagnoseAsync(WsmConfiguration config)
    {
        var result = new Dictionary<string, object?>
        {
            ["windowsVersion"] = Environment.OSVersion.VersionString,
            ["machineName"] = Environment.MachineName,
            ["configuredAccount"] = config.Account.Domain == "."
                ? $".\\{config.Account.Username}"
                : $"{config.Account.Domain}\\{config.Account.Username}",
            ["rdpEndpoint"] = $"{config.Rdp.Host}:{config.Rdp.Port}",
            ["credentialAvailable"] = _credentials.Exists(config.Rdp.Host)
        };

        try
        {
            using var tcp = new TcpClient();
            await tcp.ConnectAsync(config.Rdp.Host, config.Rdp.Port);
            result["rdpEndpointAccessible"] = true;
        }
        catch (Exception ex)
        {
            result["rdpEndpointAccessible"] = false;
            result["rdpEndpointError"] = ex.Message;
        }

        try
        {
            var sessions = _discovery.Enumerate();
            result["sessions"] = sessions.Select(s => new
            {
                s.SessionId,
                account = s.AccountName,
                domain = s.DomainName,
                state = (Native.WtsConnectState)s.WinStationState,
                windowStation = s.WindowStationName
            }).ToArray();
        }
        catch (Exception ex)
        {
            result["sessionEnumerationError"] = ex.Message;
        }

        return result;
    }
}
