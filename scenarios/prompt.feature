Feature: Conditional system prompt

  @P0 @bad
  Scenario: No skills still mentions skill is rejected
    Given no default-visible skill exists
    When the system prompt is built
    Then the prompt contains no word skill
    And invariant: prompt sections appear only when present

  @P0 @bad
  Scenario: Manual-only skill leaked into catalog is rejected
    Given a skill has disable-model-invocation true
    When the skills catalog is built
    Then the skill is omitted from the catalog
    And invariant: manual-only skills never appear in the catalog

  @P0 @happy
  Scenario: Prompt is assembled from present sections only
    Given a default-visible skill and project instructions exist
    When the system prompt is built
    Then the core names the editable transcript path and bash
    And the catalog lists name description and path
    And invariant: one core and only present sections
