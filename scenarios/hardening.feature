Feature: Production hardening

  @P0 @bad
  Scenario: Unknown tool or malformed bash arguments execute a command
    Given the model asks for an unknown tool or empty bash arguments
    When the agent loop processes the tool call
    Then no bash process is spawned and the model gets an error tool result
    And invariant: only bash with a non-empty command runs

  @P0 @bad
  Scenario: Agent error disappears after page reload
    Given the model API returns a final 4xx error
    When the request fails
    Then the journal contains an error event and the reloaded page shows it
    And invariant: every agent failure is persisted in the append-only journal

  @P0 @bad
  Scenario: Timeout seconds overflow or bypass clamp
    Given timeout_s is absurdly large
    When timeout milliseconds are computed
    Then it is clamped to 86400 seconds
    And invariant: external timeout input cannot overflow

  @P0 @happy
  Scenario: Transient failures recover and health exposes readiness
    Given the model API fails once with 500 then succeeds
    When the agent loop runs
    Then the request is retried and completes, GET /health returns ok, and UI headers include CSP and nosniff
    And invariant: only network, 408, 429 and 5xx errors are retried
