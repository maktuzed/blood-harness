Feature: Model-editable transcript and rollback

  @P0 @bad
  Scenario: Broken transcript is rejected
    Given the model writes invalid JSON to transcript.json
    When the next request is prepared
    Then the harness restores last_good and adds a harness note
    And invariant: broken edits never reach the API

  @P0 @bad
  Scenario: API-rejected edit is rolled back
    Given a valid edited transcript is rejected by the API with 4xx
    When the request fails
    Then the harness restores last_good adds a note and retries once
    And invariant: a rejected edit cannot loop forever

  @P0 @bad
  Scenario: Transcript edit during bash is overwritten is rejected
    Given the model edits transcript.json inside a bash call
    When tool results are appended
    Then the edited messages are kept with tool results appended
    And invariant: harness writes do not clobber a model edit

  @P1 @happy
  Scenario: Edited transcript is adopted
    Given the model removes old messages with bash
    When the next turn runs
    Then the model request contains the edited messages
    And invariant: session journal stays append-only for UI history
