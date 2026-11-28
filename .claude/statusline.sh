#!/bin/bash
INPUT=$(cat)

CWD=$(echo "$INPUT" | jq -r '.workspace.current_dir // .cwd')
MODEL=$(echo "$INPUT" | jq -r '.model.display_name // .model.id')

if [ -d "$CWD" ]; then
    cd "$CWD" 2>/dev/null
    BRANCH=$(git branch --show-current 2>/dev/null)
    if [ -n "$BRANCH" ]; then
        PR_INFO=$(gh pr view "$BRANCH" --json number,state --template '#{{.number}} ({{.state}})' 2>/dev/null)
        if [ -n "$PR_INFO" ]; then
            GIT_DISPLAY="🌿 $BRANCH [PR $PR_INFO]"
        else
            GIT_DISPLAY="🌿 $BRANCH [No PR]"
        fi
    else
        GIT_DISPLAY="📁 Not a git repo"
    fi
else
    GIT_DISPLAY="📁 No workspace"
fi

CTX_USED=$(echo "$INPUT" | jq -r '.context_window.total_input_tokens // empty')
CTX_TOTAL=$(echo "$INPUT" | jq -r '.context_window.context_window_size // empty')
CTX_PCT=$(echo "$INPUT" | jq -r '.context_window.used_percentage // empty')
if [ -z "$CTX_USED" ]; then
    TRANSCRIPT=$(echo "$INPUT" | jq -r '.transcript_path // empty')
    if [ -r "$TRANSCRIPT" ]; then
        CTX_USED=$(tail -n 200 "$TRANSCRIPT" | jq -rs '[.[] | select(.type == "assistant" and .message.usage != null)] | last | .message.usage // empty | (.input_tokens // 0) + (.cache_read_input_tokens // 0) + (.cache_creation_input_tokens // 0)' 2>/dev/null)
    fi
fi

CTX_DISPLAY=""
if [ -n "$CTX_USED" ]; then
    CTX_TOTAL=${CTX_TOTAL:-200000}
    CTX_DISPLAY=$(awk -v u="$CTX_USED" -v t="$CTX_TOTAL" -v p="$CTX_PCT" '
        function k(n) { return n >= 1000 ? sprintf("%dk", int(n / 1000 + 0.5)) : n }
        BEGIN { if (p == "") p = u * 100 / t; printf "🧠 ctx %s/%s (%.0f%%)", k(u), k(t), p }')
fi

LEFT="$MODEL | $GIT_DISPLAY"
if [ -z "$CTX_DISPLAY" ]; then
    echo "$LEFT"
    exit 0
fi

COLS=$(stty size 2>/dev/null </dev/tty | awk '{print $2}')
COLS=${COLS:-${COLUMNS:-$(tput cols 2>/dev/null)}}

LEFT_WIDTH=$(($(printf '%s' "$LEFT" | wc -m) + 1))
RIGHT_WIDTH=$(($(printf '%s' "$CTX_DISPLAY" | wc -m) + 1))
PAD=$((${COLS:-0} - LEFT_WIDTH - RIGHT_WIDTH - 4))

if [ -z "$COLS" ] || [ "$PAD" -lt 2 ]; then
    echo "$LEFT | $CTX_DISPLAY"
else
    printf '%s%*s%s\n' "$LEFT" "$PAD" "" "$CTX_DISPLAY"
fi
