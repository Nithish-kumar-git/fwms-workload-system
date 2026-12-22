@echo off
rem The embedded connection string that used to be here was removed.
rem Never commit database URLs or passwords to this file.
rem Production startup applies migrations through startup.sh.
rem To run one reviewed migration by hand, set DATABASE_URL privately in your
rem shell first, then run e.g.:  psql "%DATABASE_URL%" -v ON_ERROR_STOP=1 -f migrations\FILE.sql
echo Automatic migration replay from this script is disabled.
exit /b 1
