Feature: Multi-session sidebar and responsive UI

  @P0 @bad
  Scenario: Session id escapes storage or unknown session is opened
    Given a session id with slashes, dots, spaces, or a missing named session
    When GET /s/<id> or POST /s/<id> is requested
    Then it returns 404 and no path outside the sessions root is used
    And invariant: only validated existing session ids are selectable

  @P0 @happy
  Scenario: Choose and create isolated sessions from the sidebar
    Given the default session has journal events
    When a new chat is created and receives a message
    Then it has its own journal, transcript and outputs, the sidebar lists both sessions, and reset clears only the active one
    And invariant: named sessions live under <session-dir>/sessions/<id>/

  @P1 @happy
  Scenario: Native server-rendered layout stays script-free
    Given the active session page is rendered
    When the page is inspected
    Then the sidebar, composer, anchor target and session forms are plain HTML/CSS with no script tag
    And invariant: black/white server-rendered UI without JavaScript frameworks
