using SessionManager.Core;

namespace SessionManager.Service;

public sealed class Worker : BackgroundService
{
    private readonly ILogger<Worker> _logger;
    private readonly SessionController _controller;
    private readonly WsmConfiguration _configuration;

    public Worker(ILogger<Worker> logger, SessionController controller, IConfiguration configuration)
    {
        _logger = logger;
        _controller = controller;
        _configuration = new WsmConfiguration();
        configuration.GetSection("WindowsSessionManager").Bind(_configuration);
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        _logger.LogInformation("Windows Session Manager starting");
        var attempts = 0;
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                var status = await _controller.EnsureSessionAsync(_configuration, stoppingToken);
                _logger.LogInformation("Session state: {State}, SessionId: {SessionId}, Running: {RdpRunning}",
                    status.State, status.SessionId, status.RdpClientRunning);

                if (status.State == WsmSessionState.Active)
                    attempts = 0;
                else if (_configuration.Session.AutomaticRecovery)
                    attempts++;

                await Task.Delay(TimeSpan.FromSeconds(30), stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                attempts++;
                _logger.LogError(ex, "Session reconciliation failed");
                var delay = Math.Min(_configuration.Session.RetryIntervalSeconds * attempts, 300);
                await Task.Delay(TimeSpan.FromSeconds(delay), stoppingToken);
            }
        }

        await _controller.StopAsync(stoppingToken);
        _logger.LogInformation("Windows Session Manager stopping");
    }
}
