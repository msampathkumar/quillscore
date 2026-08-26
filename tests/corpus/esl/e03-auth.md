# Authentication guide

For use the API, you need first to get a token. Go to the dashboard and click on
"Create token". Copy the token because it show only one time.

Put the token in the header of your request like this. The server check the token
on every request. If token is expired, you get a 401 error and must to refresh it.

Do not share your token with other people. If someone get your token, they can
access your account.
