# Select one complete output from kscreen-doctor -o. Older versions put
# "enabled" and "primary" in the output header, newer ones have a priority row.
BEGIN { RS = "Output:"; FS = "\n" }
{
    enabled = ($1 ~ /(^|[[:space:]])enabled([[:space:]]|$)/)
    primary = ($1 ~ /(^|[[:space:]])primary([[:space:]]|$)/)
    geometry = scale = ""
    for (i = 1; i <= NF; i++) {
        split($i, field, " ")
        if (field[1] == "enabled") enabled = 1
        if (field[1] == "primary" || (field[1] == "priority" && field[2] == 1)) primary = 1
        if (field[1] == "Geometry:") geometry = field[3]
        if (field[1] == "Scale:") scale = field[2]
    }
    if (enabled && geometry ~ /^[0-9]+x[0-9]+$/ && scale + 0 > 0) {
        if (!chosen || primary) chosen = geometry " " scale
        if (primary) exit
    }
}
END { print chosen }
