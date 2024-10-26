Generates steam accounts asycnronously using playwright, and outlook accounts obtained from tavel mailbot generator and proxylogic proxies.

TODO:
switch the zutils to be able to pass the email,password,imap server (so that outlook emails can be used)
implement the usage of proxylogic proxies for both acc generation and steamgaurd on a single sticky proxy
get the stemgaurd-cli usage from ztest.py nad implmenet as a subprocess in the main acc generation 1.py
implement email database

Note:
Using anything other than outlook is a bad idea as ur email gets flagged for tos violation.
Long run:
use tavel mailbot for account generation (update a postgressql/sqlite database) and concurrently retrive emails and delete
them from the database when successfully used to make a full steamguard account