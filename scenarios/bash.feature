Feature: Bash tool parity

  @P0 @bad
  Scenario: Timeout descendants are killed
    Given a bash command starts a background child and hangs
    When the timeout fires
    Then the process group is killed and exit code 124 is reported
    And invariant: no lingering child holds the output pipe

  @P0 @bad
  Scenario: Partial output lost on timeout is rejected
    Given a bash command prints text then hangs
    When the timeout fires
    Then the partial output is kept and saved
    And invariant: timeout never discards captured bytes

  @P1 @happy
  Scenario: Bash returns combined elapsed output and saved path
    Given a bash command prints to stdout and stderr
    When it exits
    Then combined output exit code elapsed and output path are returned
    And invariant: full output stays on disk when the model sees a cap
