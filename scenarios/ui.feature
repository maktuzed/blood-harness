Feature: Black and white UI events

  @P0 @bad
  Scenario: UI misses meter or transcript edit events
    Given the journal has meter and transcript edit events
    When the page is rendered
    Then the page shows the meter line and transcript edit note
    And invariant: append-only journal drives UI history

  @P0 @happy
  Scenario: UI stays script-free and black and white
    Given a session with meter and transcript edit events
    When the page is rendered
    Then it contains no script tag and no external asset
    And invariant: server rendered HTML only
