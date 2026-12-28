Feature: Skills catalog and manual invocation

  @P0 @bad
  Scenario: Unknown manual skill is rejected
    Given the user sends /skill:missing do this
    When the web post is handled
    Then it returns an error and does not call the model
    And invariant: unknown skills are rejected before the agent loop

  @P0 @happy
  Scenario: Manual skill expands full text
    Given a manual-only skill named blood exists
    When the user sends /skill:blood fix the test
    Then the request contains the full skill body inside a skill tag
    And the remaining text follows the skill
    And invariant: manual skill text reaches the model

  @P0 @happy
  Scenario: Default-visible skill appears only as name description and path
    Given a default-visible skill named demo exists
    When the system prompt is built
    Then the catalog contains the name description and SKILL.md path
    And invariant: the model decides whether to read the file
