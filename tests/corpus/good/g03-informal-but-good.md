# Debugging flaky tests

Flaky tests are the worst. Here's the trick that fixed most of ours.

Run the suite 50 times in a loop and log which tests fail. Nine times out of ten
it's a shared fixture that isn't reset between runs. Grep the failures, find the
shared state, reset it in teardown.

If that doesn't work, it's usually a timing bug: something assumes an async call
finished when it hasn't. Add an explicit await and the flake goes away.
