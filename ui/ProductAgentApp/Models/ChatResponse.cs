using System.Text.Json.Serialization;

namespace ProductAgentApp.Models;

public sealed class ChatResponse
{
    [JsonPropertyName("answer")]
    public string Answer { get; set; } = string.Empty;

    [JsonPropertyName("thread_id")]
    public string ThreadId { get; set; } = "ui-session";

    [JsonPropertyName("traces")]
    public List<Dictionary<string, object>> Traces { get; set; } = [];
}
