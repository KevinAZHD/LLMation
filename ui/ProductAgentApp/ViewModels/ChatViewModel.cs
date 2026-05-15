using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Runtime.CompilerServices;
using ProductAgentApp.Models;
using ProductAgentApp.Services;

namespace ProductAgentApp.ViewModels;

public sealed class ChatViewModel : INotifyPropertyChanged
{
    private readonly AgentApiClient _apiClient;
    private string _currentMessage = string.Empty;
    private bool _isBusy;
    private string? _error;

    public ChatViewModel(AgentApiClient apiClient)
    {
        _apiClient = apiClient;
    }

    public event PropertyChangedEventHandler? PropertyChanged;

    public ObservableCollection<ChatMessage> Messages { get; } = [];

    public string ThreadId { get; } = "ui-session";

    public string CurrentMessage
    {
        get => _currentMessage;
        set
        {
            if (SetField(ref _currentMessage, value))
            {
                OnPropertyChanged(nameof(CanSend));
            }
        }
    }

    public bool IsBusy
    {
        get => _isBusy;
        private set
        {
            if (SetField(ref _isBusy, value))
            {
                OnPropertyChanged(nameof(CanSend));
            }
        }
    }

    public string? Error
    {
        get => _error;
        private set => SetField(ref _error, value);
    }

    public bool CanSend => !IsBusy && !string.IsNullOrWhiteSpace(CurrentMessage);

    public async Task SendAsync()
    {
        var message = CurrentMessage.Trim();
        if (!CanSend)
        {
            return;
        }

        CurrentMessage = string.Empty;
        Error = null;
        AddMessage("user", message);
        IsBusy = true;

        try
        {
            var response = await _apiClient.SendMessageAsync(message, ThreadId);
            AddMessage("assistant", response.Answer);
        }
        catch (Exception ex)
        {
            Error = $"No se pudo contactar con FastAPI: {ex.Message}";
        }
        finally
        {
            IsBusy = false;
        }
    }

    private void AddMessage(string role, string content)
    {
        Messages.Add(new ChatMessage(role, content));
        OnPropertyChanged(nameof(Messages));
    }

    public void ClearMessages()
    {
        Messages.Clear();
        Error = null;
        OnPropertyChanged(nameof(Messages));
    }

    private bool SetField<T>(ref T field, T value, [CallerMemberName] string? propertyName = null)
    {
        if (EqualityComparer<T>.Default.Equals(field, value))
        {
            return false;
        }

        field = value;
        OnPropertyChanged(propertyName);
        return true;
    }

    private void OnPropertyChanged([CallerMemberName] string? propertyName = null)
    {
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
    }
}
