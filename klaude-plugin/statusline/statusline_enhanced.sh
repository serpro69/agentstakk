#!/bin/bash

set -f

input=$(cat)

if [ -z "$input" ]; then
  printf "Claude"
  exit 0
fi

# ── Theme ────────────────────────────────────────────────
load_theme() {
  local theme="${CLAUDE_STATUSLINE_THEME:-default}"
  local mode="${CLAUDE_STATUSLINE_MODE:-dark}"

  case "${theme}" in
  darcula)
    case "${mode}" in
    light)
      blue='\033[38;2;0;51;179m'
      orange='\033[38;2;174;92;0m'
      green='\033[38;2;6;125;23m'
      cyan='\033[38;2;0;112;128m'
      red='\033[38;2;192;0;0m'
      yellow='\033[38;2;158;136;13m'
      white='\033[38;2;46;46;46m'
      magenta='\033[38;2;135;16;148m'
      ;;
    *)
      blue='\033[38;2;104;151;187m'
      orange='\033[38;2;204;120;50m'
      green='\033[38;2;106;135;89m'
      cyan='\033[38;2;41;153;153m'
      red='\033[38;2;188;63;60m'
      yellow='\033[38;2;187;181;41m'
      white='\033[38;2;169;183;198m'
      magenta='\033[38;2;152;118;170m'
      ;;
    esac
    ;;
  nord)
    case "${mode}" in
    light)
      blue='\033[38;2;94;129;172m'
      orange='\033[38;2;208;135;112m'
      green='\033[38;2;119;147;96m'
      cyan='\033[38;2;67;76;94m'
      red='\033[38;2;191;97;106m'
      yellow='\033[38;2;171;138;63m'
      white='\033[38;2;59;66;82m'
      magenta='\033[38;2;143;107;138m'
      ;;
    *)
      blue='\033[38;2;136;192;208m'
      orange='\033[38;2;208;135;112m'
      green='\033[38;2;163;190;140m'
      cyan='\033[38;2;143;188;187m'
      red='\033[38;2;191;97;106m'
      yellow='\033[38;2;235;203;139m'
      white='\033[38;2;216;222;233m'
      magenta='\033[38;2;180;142;173m'
      ;;
    esac
    ;;
  catppuccin)
    case "${mode}" in
    light)
      blue='\033[38;2;30;102;245m'
      orange='\033[38;2;254;100;11m'
      green='\033[38;2;64;160;43m'
      cyan='\033[38;2;23;146;153m'
      red='\033[38;2;210;15;57m'
      yellow='\033[38;2;223;142;29m'
      white='\033[38;2;76;79;105m'
      magenta='\033[38;2;136;57;239m'
      ;;
    *)
      blue='\033[38;2;137;180;250m'
      orange='\033[38;2;250;179;135m'
      green='\033[38;2;166;227;161m'
      cyan='\033[38;2;148;226;213m'
      red='\033[38;2;243;139;168m'
      yellow='\033[38;2;249;226;175m'
      white='\033[38;2;205;214;244m'
      magenta='\033[38;2;203;166;247m'
      ;;
    esac
    ;;
  *)
    blue='\033[38;2;0;153;255m'
    orange='\033[38;2;255;176;85m'
    green='\033[38;2;0;175;80m'
    cyan='\033[38;2;86;182;194m'
    red='\033[38;2;255;85;85m'
    yellow='\033[38;2;230;200;0m'
    white='\033[38;2;220;220;220m'
    magenta='\033[38;2;180;140;255m'
    ;;
  esac
}
load_theme

dim='\033[2m'
reset='\033[0m'

sep=" ${dim}│${reset} "

cache_dir="/tmp/claude"
mkdir -p "$cache_dir"

# Usage colour thresholds. The usage endpoint's meter overrides these.
warn_at=75
crit_at=90

# ── Helpers ─────────────────────────────────────────────
format_tokens() {
  local num=$1
  if [ "$num" -ge 1000000 ]; then
    awk "BEGIN {printf \"%.1fm\", $num / 1000000}"
  elif [ "$num" -ge 1000 ]; then
    awk "BEGIN {printf \"%.0fk\", $num / 1000}"
  else
    printf "%d" "$num"
  fi
}

color_for_pct() {
  local pct=$1
  if [ "$pct" -ge 90 ]; then
    printf "%s" "$red"
  elif [ "$pct" -ge 70 ]; then
    printf "%s" "$yellow"
  elif [ "$pct" -ge 50 ]; then
    printf "%s" "$orange"
  else
    printf "%s" "$green"
  fi
}

color_for_usage() {
  local pct=$1
  if [ "$pct" -ge "$crit_at" ]; then
    printf "%s" "$red"
  elif [ "$pct" -ge "$warn_at" ]; then
    printf "%s" "$yellow"
  else
    printf "%s" "$green"
  fi
}

build_bar() {
  local pct=$1
  local width=$2
  [ "$pct" -lt 0 ] 2>/dev/null && pct=0
  [ "$pct" -gt 100 ] 2>/dev/null && pct=100

  local filled=$((pct * width / 100))
  local empty=$((width - filled))
  local bar_color
  bar_color=$(color_for_usage "$pct")

  local filled_str="" empty_str=""
  for ((i = 0; i < filled; i++)); do filled_str+="●"; done
  for ((i = 0; i < empty; i++)); do empty_str+="○"; done

  printf "%s%s%s%s%s" "${bar_color}" "${filled_str}" "${dim}" "${empty_str}" "${reset}"
}

iso_to_epoch() {
  local iso_str="$1"

  local epoch
  epoch=$(date -d "${iso_str}" +%s 2>/dev/null)
  if [ -n "$epoch" ]; then
    echo "$epoch"
    return 0
  fi

  local stripped="${iso_str%%.*}"
  stripped="${stripped%%Z}"
  stripped="${stripped%%+*}"
  stripped="${stripped%%-[0-9][0-9]:[0-9][0-9]}"

  if [[ "$iso_str" == *"Z"* ]] || [[ "$iso_str" == *"+00:00"* ]] || [[ "$iso_str" == *"-00:00"* ]]; then
    epoch=$(env TZ=UTC date -j -f "%Y-%m-%dT%H:%M:%S" "$stripped" +%s 2>/dev/null)
  else
    epoch=$(date -j -f "%Y-%m-%dT%H:%M:%S" "$stripped" +%s 2>/dev/null)
  fi

  if [ -n "$epoch" ]; then
    echo "$epoch"
    return 0
  fi

  return 1
}

format_epoch() {
  local epoch="$1"
  local style="$2"
  [ -z "$epoch" ] && return

  local fmt
  case "$style" in
  time) fmt="%l:%M%p" ;;
  datetime) fmt="%b %-d, %l:%M%p" ;;
  *) fmt="%b %-d" ;;
  esac

  { date -j -r "$epoch" +"$fmt" 2>/dev/null || date -d "@$epoch" +"$fmt" 2>/dev/null; } |
    sed 's/  */ /g; s/^ //; s/\.//g' | tr '[:upper:]' '[:lower:]'
}

# Projects when a usage window reaches 100% if the average rate since the
# window opened continues. Silent below 20%, where early bursts mislead.
pace_note() {
  local pct=$1 resets=$2 window=$3 style=$4
  [ -z "$resets" ] && return
  [ "$pct" -lt 20 ] || [ "$pct" -ge 100 ] && return

  local now elapsed eta
  now=$(date +%s)
  elapsed=$((now - (resets - window)))
  [ "$elapsed" -le 0 ] && return

  eta=$((now + elapsed * (100 - pct) / pct))
  [ "$eta" -ge "$resets" ] && return
  printf " %s↗ 100%% by %s%s" "$yellow" "$(format_epoch "$eta" "$style")" "$reset"
}

# usage_line LABEL PCT RESETS_EPOCH WINDOW_SECONDS RESET_STYLE
usage_line() {
  local label=$1 pct=$2 resets=$3 window=$4 style=$5
  local color mark=""
  color=$(color_for_usage "$pct")
  [ "$pct" -ge "$warn_at" ] && mark="⚠"

  printf "%s%-7s%s %s %s%3d%%%s%s" "$white" "$label" "$reset" "$(build_bar "$pct" 10)" "$color" "$pct" "$mark" "$reset"
  [ -n "$resets" ] && printf " %s⟳%s %s%s%s" "$dim" "$reset" "$white" "$(format_epoch "$resets" "$style")" "$reset"
  [ -n "$window" ] && pace_note "$pct" "$resets" "$window" "$style"
}

# ── Extract JSON data ───────────────────────────────────
# One jq pass; @sh quotes every value so eval only assigns variables.
eval "$(jq -r '
  def s: if . == null then "" else tostring end;
  def pct: if . == null then "" else (. + 0.5 | floor | tostring) end;
  def int: if . == null then "" else (floor | tostring) end;
  (.context_window // {}) as $cw
  | (.prompt_cache // {}) as $pc
  | @sh "session_id=\(.session_id | s)",
    @sh "cc_version=\(.version | s)",
    @sh "model_name=\(.model.display_name // "Claude")",
    @sh "effort=\(.effort.level | s)",
    @sh "thinking=\(.thinking.enabled | s)",
    @sh "cwd=\(.workspace.current_dir // .cwd | s)",
    @sh "size=\($cw.context_window_size // 0)",
    @sh "current=\(($cw.current_usage // {}) | (.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))",
    @sh "duration_ms=\(.cost.total_duration_ms | int)",
    @sh "five_hour_pct=\(.rate_limits.five_hour.used_percentage | pct)",
    @sh "five_hour_reset=\(.rate_limits.five_hour.resets_at | int)",
    @sh "seven_day_pct=\(.rate_limits.seven_day.used_percentage | pct)",
    @sh "seven_day_reset=\(.rate_limits.seven_day.resets_at | int)",
    @sh "pc_present=\(.prompt_cache != null)",
    @sh "pc_observed=\($pc.caching_observed | s)",
    @sh "pc_warm=\($pc.warm | s)",
    @sh "pc_ttl=\($pc.ttl | s)",
    @sh "pc_expires=\($pc.expires_at | int)",
    @sh "pc_hit=\(if $pc.hit_ratio == null then "" else ($pc.hit_ratio * 100 | pct) end)",
    @sh "pc_misses=\($pc.misses // 0)",
    @sh "pc_cause=\($pc.last_miss_cause.causes // [] | join(","))",
    @sh "pc_recache=\($pc.recache_tokens_if_cold | int)"
' <<<"$input" 2>/dev/null)"

current=${current:-0}
[ "${size:-0}" -eq 0 ] 2>/dev/null && size=200000

used_tokens=$(format_tokens "$current")
total_tokens=$(format_tokens "$size")

if [ "$size" -gt 0 ]; then
  pct_used=$((current * 100 / size))
else
  pct_used=0
fi

# Older Claude Code versions send no thinking field.
if [ -z "$thinking" ]; then
  thinking=false
  settings_path="$HOME/.claude/settings.json"
  if [ -f "$settings_path" ]; then
    thinking=$(jq -r '.alwaysThinkingEnabled // false' "$settings_path" 2>/dev/null)
  fi
fi

# ── LINE 1: Model │ Context % │ Directory (branch) │ Session │ Thinking ──
pct_color=$(color_for_pct "$pct_used")
[ -z "$cwd" ] && cwd=$(pwd)
dirname=$(basename "$cwd")

# git status is slow in large repositories, so cache it per session for 5s.
git_branch=""
git_dirty=""
git_cache="${cache_dir}/statusline-git-${session_id}"
git_fresh=false
if [ -n "$session_id" ] && [ -f "$git_cache" ]; then
  git_mtime=$(stat -c %Y "$git_cache" 2>/dev/null || stat -f %m "$git_cache" 2>/dev/null || echo 0)
  if [ $(($(date +%s) - git_mtime)) -lt 5 ]; then
    { read -r cached_cwd; read -r git_branch; read -r git_dirty; } <"$git_cache"
    [ "$cached_cwd" = "$cwd" ] && git_fresh=true
  fi
fi
if ! $git_fresh; then
  git_branch=""
  git_dirty=""
  if git -C "$cwd" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git_branch=$(git -C "$cwd" symbolic-ref --short HEAD 2>/dev/null)
    if [ -n "$(git -C "$cwd" status --porcelain 2>/dev/null)" ]; then
      git_dirty="*"
    fi
  fi
  [ -n "$session_id" ] && printf "%s\n%s\n%s\n" "$cwd" "$git_branch" "$git_dirty" >"$git_cache"
fi

session_duration=""
if [ -n "$duration_ms" ]; then
  elapsed=$((duration_ms / 1000))
  if [ "$elapsed" -ge 3600 ]; then
    session_duration="$((elapsed / 3600))h$(((elapsed % 3600) / 60))m"
  elif [ "$elapsed" -ge 60 ]; then
    session_duration="$((elapsed / 60))m"
  else
    session_duration="${elapsed}s"
  fi
fi

line1="${blue}${model_name}${reset}"
[ -n "$effort" ] && line1+=" ${dim}·${reset} ${white}${effort}${reset}"
line1+="${sep}"
line1+="✍️ ${pct_color}${pct_used}%${reset}"
line1+="${sep}"
line1+="${cyan}${dirname}${reset}"
if [ -n "$git_branch" ]; then
  line1+=" ${green}(${git_branch}${red}${git_dirty}${green})${reset}"
fi
if [ -n "$session_duration" ]; then
  line1+="${sep}"
  line1+="${dim}⏱ ${reset}${white}${session_duration}${reset}"
fi
line1+="${sep}"
if [ "$thinking" = "true" ]; then
  line1+="${magenta}◐ thinking${reset}"
else
  line1+="${dim}◑ thinking${reset}"
fi

# ── LINE 2: SessionId ──

line2="${magenta}${dim}${session_id}${reset}"

# ── Prompt cache line ───────────────────────────────────
# Claude Code re-runs the statusline when the cache expires, so the cold
# state appears without a refresh interval.
cache_line=""
if [ "$pc_present" = "true" ]; then
  if [ "$pc_observed" != "true" ]; then
    cache_line="${dim}off${reset}"
  else
    [ -n "$pc_hit" ] && cache_line="${white}${pc_hit}% hit${reset}"
    [ -n "$cache_line" ] && cache_line+=" ${dim}·${reset} "
    if [ "$pc_warm" = "true" ]; then
      cache_line+="${green}warm ${pc_ttl}${reset}"
      [ -n "$pc_expires" ] && cache_line+=" ${dim}until${reset} ${white}$(format_epoch "$pc_expires" "time")${reset}"
    else
      cache_line+="${red}cold${reset}"
      [ -n "$pc_recache" ] && [ "$pc_recache" -gt 0 ] &&
        cache_line+=" ${dim}·${reset} ${red}next msg re-caches $(format_tokens "$pc_recache")${reset}"
    fi
    if [ "$pc_misses" -gt 0 ]; then
      miss_word="misses"
      [ "$pc_misses" -eq 1 ] && miss_word="miss"
      cache_line+=" ${dim}·${reset} ${yellow}${pc_misses} ${miss_word}${reset}"
      [ -n "$pc_cause" ] && cache_line+=" ${dim}(${pc_cause})${reset}"
    fi
  fi
fi

# ── OAuth token resolution ──────────────────────────────
get_oauth_token() {
  local token=""

  if [ -n "$CLAUDE_CODE_OAUTH_TOKEN" ]; then
    echo "$CLAUDE_CODE_OAUTH_TOKEN"
    return 0
  fi

  if command -v security >/dev/null 2>&1; then
    local blob
    blob=$(security find-generic-password -s "Claude Code-credentials" -w 2>/dev/null)
    if [ -n "$blob" ]; then
      token=$(echo "$blob" | jq -r '.claudeAiOauth.accessToken // empty' 2>/dev/null)
      if [ -n "$token" ] && [ "$token" != "null" ]; then
        echo "$token"
        return 0
      fi
    fi
  fi

  local creds_file="${HOME}/.claude/.credentials.json"
  if [ -f "$creds_file" ]; then
    token=$(jq -r '.claudeAiOauth.accessToken // empty' "$creds_file" 2>/dev/null)
    if [ -n "$token" ] && [ "$token" != "null" ]; then
      echo "$token"
      return 0
    fi
  fi

  if command -v secret-tool >/dev/null 2>&1; then
    local blob
    blob=$(timeout 2 secret-tool lookup service "Claude Code-credentials" 2>/dev/null)
    if [ -n "$blob" ]; then
      token=$(echo "$blob" | jq -r '.claudeAiOauth.accessToken // empty' 2>/dev/null)
      if [ -n "$token" ] && [ "$token" != "null" ]; then
        echo "$token"
        return 0
      fi
    fi
  fi

  echo ""
}

# ── Fetch usage data (cached) ──────────────────────────
# Account-wide data, so one cache file serves every session. Stdin carries
# the 5-hour and weekly windows; only this endpoint reports per-model
# weekly limits (e.g. Fable), extra usage and the meter thresholds.
cache_file="${cache_dir}/statusline-usage-cache.json"
cache_max_age=60

needs_refresh=true
usage_data=""

if [ -f "$cache_file" ]; then
  cache_mtime=$(stat -c %Y "$cache_file" 2>/dev/null || stat -f %m "$cache_file" 2>/dev/null)
  now=$(date +%s)
  cache_age=$((now - cache_mtime))
  if [ "$cache_age" -lt "$cache_max_age" ]; then
    needs_refresh=false
    usage_data=$(cat "$cache_file" 2>/dev/null)
  fi
fi

if $needs_refresh; then
  token=$(get_oauth_token)
  if [ -n "$token" ] && [ "$token" != "null" ]; then
    response=$(curl -s --max-time 5 \
      -H "Accept: application/json" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer $token" \
      -H "anthropic-beta: oauth-2025-04-20" \
      -H "User-Agent: claude-code/${cc_version:-2.1.159}" \
      "https://api.anthropic.com/api/oauth/usage" 2>/dev/null)
    if [ -n "$response" ] && echo "$response" | jq -e '.five_hour' >/dev/null 2>&1; then
      usage_data="$response"
      echo "$response" >"$cache_file"
    fi
  fi
  if [ -z "$usage_data" ] && [ -f "$cache_file" ]; then
    usage_data=$(cat "$cache_file" 2>/dev/null)
  fi
fi

ep_ok=false
if [ -n "$usage_data" ]; then
  ep_vars=$(jq -r '
    def s: if . == null then "" else tostring end;
    def pct: if . == null then "" else (. + 0.5 | floor | tostring) end;
    @sh "warn_at=\(.meter.warning // 75 | floor)",
    @sh "crit_at=\(.meter.critical // 90 | floor)",
    @sh "ep_five_hour_pct=\(.five_hour.utilization | pct)",
    @sh "ep_five_hour_reset=\(.five_hour.resets_at | s)",
    @sh "ep_seven_day_pct=\(.seven_day.utilization | pct)",
    @sh "ep_seven_day_reset=\(.seven_day.resets_at | s)",
    @sh "extra_enabled=\(.extra_usage.is_enabled // false)",
    @sh "extra_used_minor=\(.extra_usage.used_credits // 0)",
    @sh "extra_limit_minor=\(.extra_usage.monthly_limit // 0)",
    @sh "extra_pct=\(.extra_usage as $x | $x.utilization // (if ($x.monthly_limit // 0) > 0 then ($x.used_credits // 0) * 100 / $x.monthly_limit else 0 end) | pct)",
    @sh "scoped=\([.limits[]? | select(.kind == "weekly_scoped")
      | "\(.scope.model.display_name // "scoped" | ascii_downcase)\t\(.percent_precise // .percent | pct)\t\(.resets_at | s)"]
      | join("\n"))"
  ' <<<"$usage_data" 2>/dev/null) && eval "$ep_vars" && ep_ok=true
fi

# ── Rate limit lines ────────────────────────────────────
# Prefer stdin: it updates with every response. The endpoint covers the
# start of a session, before the first response brings rate_limits.
rate_lines=""

if [ -z "$five_hour_pct" ] && $ep_ok && [ -n "$ep_five_hour_pct" ]; then
  five_hour_pct=$ep_five_hour_pct
  five_hour_reset=$(iso_to_epoch "$ep_five_hour_reset")
fi
if [ -z "$seven_day_pct" ] && $ep_ok && [ -n "$ep_seven_day_pct" ]; then
  seven_day_pct=$ep_seven_day_pct
  seven_day_reset=$(iso_to_epoch "$ep_seven_day_reset")
fi

add_rate_line() {
  [ -n "$rate_lines" ] && rate_lines+="\n"
  rate_lines+="$1"
}

[ -n "$five_hour_pct" ] &&
  add_rate_line "$(usage_line current "$five_hour_pct" "$five_hour_reset" 18000 time)"
[ -n "$seven_day_pct" ] &&
  add_rate_line "$(usage_line weekly "$seven_day_pct" "$seven_day_reset" 604800 datetime)"

if $ep_ok; then
  # Per-model weekly limits, e.g. Fable, labelled by the model's name.
  while IFS=$'\t' read -r scoped_name scoped_pct scoped_reset_iso; do
    [ -z "$scoped_pct" ] && continue
    add_rate_line "$(usage_line "$scoped_name" "$scoped_pct" "$(iso_to_epoch "$scoped_reset_iso")" 604800 datetime)"
  done <<<"$scoped"

  if [ "$extra_enabled" = "true" ]; then
    extra_used=$(awk "BEGIN {printf \"%.2f\", $extra_used_minor / 100}")
    extra_limit=$(awk "BEGIN {printf \"%.2f\", $extra_limit_minor / 100}")
    extra_bar=$(build_bar "$extra_pct" 10)
    extra_pct_color=$(color_for_usage "$extra_pct")

    extra_reset=$(date -v+1m -v1d +"%b %-d" 2>/dev/null | tr '[:upper:]' '[:lower:]')
    if [ -z "$extra_reset" ]; then
      extra_reset=$(date -d "$(date +%Y-%m-01) +1 month" +"%b %-d" 2>/dev/null | tr '[:upper:]' '[:lower:]')
    fi

    add_rate_line "${white}extra${reset}   ${extra_bar} ${extra_pct_color}\$${extra_used}${dim}/${reset}${white}\$${extra_limit}${reset} ${dim}⟳${reset} ${white}${extra_reset}${reset}"
  fi
fi

# ── Output ──────────────────────────────────────────────
printf "%b" "$line1"
printf "%b" "\n${dim}sid${reset}     $line2"
[ -n "$cache_line" ] && printf "%b" "\n${dim}cache${reset}   $cache_line"
[ -n "$rate_lines" ] && printf "\n\n%b" "$rate_lines"

exit 0
