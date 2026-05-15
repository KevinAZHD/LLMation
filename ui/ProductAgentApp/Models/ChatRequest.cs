using System.Text.Json.Serialization;

namespace ProductAgentApp.Models;

public sealed class ChatRequest
{
    [JsonPropertyName("message")]
    public string Message { get; set; } = string.Empty;

    [JsonPropertyName("thread_id")]
    public string ThreadId { get; set; } = "ui-session";
}
