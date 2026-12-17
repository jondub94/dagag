serial.redirectToUSB()
serial.setBaudRate(BaudRate.BaudRate115200)
basic.showIcon(IconNames.EighthNote)
serial.onDataReceived(serial.delimiters(Delimiters.NewLine), function () {
    let line = serial.readUntil(serial.delimiters(Delimiters.NewLine)).trim()
    if (line.charAt(0) == "T") {
        let f = parseInt(line.substr(2))
        if (f > 0) {
            music.ringTone(f)
            led.plotBrightness(2, 4, 255)
        }
    } else if (line == "S") {
        music.stopAllSounds()
        led.unplot(2, 4)
    }
})
