@echo off
setlocal DisableDelayedExpansion
wsl -d Ubuntu -u root --cd "%~dp0." --exec bash -c "shopt -s nullglob nocaseglob; files=(*.jpg *.jpeg *.png); if (( ${#files[@]} == 0 )); then echo 'No JPG or PNG photos in the forwarding folder.'; exit 1; fi; for file in \"${files[@]}\"; do sh /mnt/c/electronic_classifier/container/manage.sh import \"$PWD/$file\" || exit 1; done; echo 'Photos imported.'"
exit /b %errorlevel%
