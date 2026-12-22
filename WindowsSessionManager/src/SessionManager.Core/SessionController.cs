namespace SessionManager.Core;

public sealed class SessionController
{
    private readonly SessionDiscovery _discovery;
    private readonly IRdpSessionClient _rdp;
    private readonly object _sync = new();
    private WsmSessionState _state = WsmSessionState.Stopped;

    public SessionController(SessionDiscovery discovery, IRdpSessionClient rdp)
    {
        _discovery = discovery;
        _rdp = rdp;
    }

    public WsmSessionState State
    {
        get { lock (_sync) return _state; }
        private set { lock (_sync) _state = value; }
    }

    public SessionStatus GetStatus(WsmConfiguration config)
    {
        var account = config.Account;
        var session = _discovery.FindForAccount(account.Domain, account.Username);
        return new SessionStatus
        {
            State = session is null ? State : session.IsActive ? WsmSessionState.Active : WsmSessionState.Disconnected,
            SessionId = session?.SessionId,
            Account = session is null ? null : $"{session.DomainName}\\{session.AccountName}",
            WindowStation = session?.WindowStationName,
            RdpClientRunning = _rdp.IsRunning,
            UpdatedAt = DateTimeOffset.Now
        };
    }

    public async Task<SessionStatus> EnsureSessionAsync(WsmConfiguration config, CancellationToken cancellationToken)
    {
        State = WsmSessionState.Starting;
        var existing = _discovery.FindForAccount(config.Account.Domain, config.Account.Username);
        if (existing is not null && config.Session.ReuseExisting)
        {
            if (existing.IsActive)
            {
                State = WsmSessionState.Active;
                return GetStatus(config);
            }

            State = WsmSessionState.Disconnected;
        }
        else
        {
            State = WsmSessionState.Connecting;
        }

        if (State == WsmSessionState.Connecting || State == WsmSessionState.Disconnected)
        {
            State = WsmSessionState.Connecting;
            await _rdp.StartAsync(config, cancellationToken);
        }
        State = WsmSessionState.Authenticating;

        for (var i = 0; i < config.Session.MaxRetryAttempts && !cancellationToken.IsCancellationRequested; i++)
        {
            await Task.Delay(TimeSpan.FromSeconds(config.Session.RetryIntervalSeconds), cancellationToken);
            var session = _discovery.FindForAccount(config.Account.Domain, config.Account.Username);
            if (session?.IsActive == true)
            {
                State = WsmSessionState.Active;
                return GetStatus(config);
            }
        }

        State = WsmSessionState.Degraded;
        return GetStatus(config);
    }

    public async Task StopAsync(CancellationToken cancellationToken)
    {
        await _rdp.StopAsync(cancellationToken);
        State = WsmSessionState.Disconnected;
    }
}
