/^# frequency/ { freq = $4 + 0; next }
/^#/ { next }
NF == 0 { next }
{
    n[freq]++
    i = n[freq]
    extra = (NF >= 4) ? " " $3 " " $4 : ""
    data[freq, i] = $1 " " freq " " $2 extra
    if (!(freq in seen)) {
        seen[freq] = 1
        nfreq++
        freqs[nfreq] = freq
    }
}
END {
    for (i = 1; i <= nfreq; i++)
        for (j = i + 1; j <= nfreq; j++)
            if (freqs[i] > freqs[j]) {
                tmp = freqs[i]; freqs[i] = freqs[j]; freqs[j] = tmp
            }
    for (f = 1; f <= nfreq; f++) {
        freq = freqs[f]
        for (i = 1; i <= n[freq]; i++)
            print data[freq, i]
        if (f < nfreq) { print ""; print "" }
    }
}
