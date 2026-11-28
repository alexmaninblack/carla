#!/bin/bash
# Open an interactive SSH session without recording credentials.
set -u

printf 'Connect to the Ironhide lab host (10.13.64.242)\n'
printf 'SSH username [testrpi5]: '
IFS= read -r lab_user || exit 1
lab_user=${lab_user:-testrpi5}
if [[ -z "$lab_user" || "$lab_user" == *[[:space:]]* ]]; then
    printf 'Enter a non-empty username without whitespace.\n'
    exit 1
fi

printf '\nEnter your password at the SSH prompt. Password input is not displayed.\n'
/usr/bin/ssh \
    -o StrictHostKeyChecking=yes \
    -o PubkeyAuthentication=no \
    -o PreferredAuthentications=keyboard-interactive,password \
    -o ForwardAgent=no \
    -o ClearAllForwardings=yes \
    -o ConnectTimeout=10 \
    -l "$lab_user" 10.13.64.242
lab_status=$?
printf '\nSSH session ended (exit code %s). Press Enter to close.\n' "$lab_status"
IFS= read -r _
exit "$lab_status"
