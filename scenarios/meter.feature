Feature: Harness meter after every turn

  @P0 @bad
  Scenario: Meter skipped is rejected
    Given a model turn completes
    When the harness records the turn
    Then one harness meter line is appended to the transcript and journal
    And invariant: every turn has exactly one meter line

  @P0 @happy
  Scenario: Meter reports turn context tokens and elapsed
    Given API usage reports prompt and completion tokens
    When the meter line is formatted
    Then it shows turn number context tokens in out and elapsed
    And invariant: missing usage falls back to a byte estimate
