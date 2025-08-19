import dayjs from 'dayjs'

export function toIso(dateStr, timeStr) {
    if (!dateStr || !timeStr) return null
    return `${dateStr}T${timeStr}:00`
}

export function nice(dt) {
    if (!dt) return ''
    return dayjs(dt).format('YYYY-MM-DD HH:mm')
}
