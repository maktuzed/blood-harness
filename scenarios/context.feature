Feature: Conditional task context and named MCP config

  @P0 @bad
  Scenario: Optional context leaks when absent
    Given no skills no AGENTS.md and no MCP config
    When the prompt context is built
    Then no skills project instructions or MCP section appears
    And invariant: each optional context section is conditional

  @P1 @happy
  Scenario: Task context lists environment instructions skills and MCP names
    Given AGENTS.md exists and named MCP servers are configured
    When the prompt is built
    Then it contains environment project instructions skills and MCP names
    And the MCP note names mcp-client commands
    And invariant: MCP tools stay reachable from bash
