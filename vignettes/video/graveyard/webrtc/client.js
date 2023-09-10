// get DOM elements
var dataChannelLog = document.getElementById("data-channel"),
    iceConnectionLog = document.getElementById("ice-connection-state"),
    iceGatheringLog = document.getElementById("ice-gathering-state"),
    signalingLog = document.getElementById("signaling-state");
statsLog = document.getElementById("stats");

// peer connection
var pc = null;

// data channel
var dc = null,
    dcInterval = null;

function createPeerConnection() {
    var config = {
        sdpSemantics: "unified-plan",
    };

    pc = new RTCPeerConnection(config);

    // register some listeners to help debugging
    pc.addEventListener(
        "icegatheringstatechange",
        function () {
            iceGatheringLog.textContent += " -> " + pc.iceGatheringState;
        },
        false
    );
    iceGatheringLog.textContent = pc.iceGatheringState;

    pc.addEventListener(
        "iceconnectionstatechange",
        function () {
            iceConnectionLog.textContent += " -> " + pc.iceConnectionState;
        },
        false
    );
    iceConnectionLog.textContent = pc.iceConnectionState;

    pc.addEventListener(
        "signalingstatechange",
        function () {
            signalingLog.textContent += " -> " + pc.signalingState;
        },
        false
    );
    signalingLog.textContent = pc.signalingState;

    // connect audio / video
    pc.addEventListener("track", function (evt) {
        document.getElementById("video").srcObject = evt.streams[0];
    });

    return pc;
}

function negotiate() {
    pc.addTransceiver("video", { direction: "recvonly" });

    return pc
        .createOffer()
        .then(function (offer) {
            return pc.setLocalDescription(offer);
        })
        .then(function () {
            // wait for ICE gathering to complete
            return new Promise(function (resolve) {
                if (pc.iceGatheringState === "complete") {
                    resolve();
                } else {
                    function checkState() {
                        if (pc.iceGatheringState === "complete") {
                            pc.removeEventListener(
                                "icegatheringstatechange",
                                checkState
                            );
                            resolve();
                        }
                    }
                    pc.addEventListener("icegatheringstatechange", checkState);
                }
            });
        })
        .then(function () {
            var offer = pc.localDescription;

            document.getElementById("offer-sdp").textContent = offer.sdp;

            return fetch("/offer", {
                body: JSON.stringify({
                    sdp: offer.sdp,
                    type: offer.type,
                }),
                headers: {
                    "Content-Type": "application/json",
                },
                method: "POST",
            });
        })
        .then(function (response) {
            return response.json();
        })
        .then(function (answer) {
            document.getElementById("answer-sdp").textContent = answer.sdp;
            return pc.setRemoteDescription(answer);
        })
        .catch(function (e) {
            alert(e);
        });
}

function start() {
    // document.getElementById("start").style.display = "none";

    pc = createPeerConnection();

    if (true) {
        dc = pc.createDataChannel("chat");
        dc.onclose = function () {
            clearInterval(dcInterval);
            dataChannelLog.textContent += "- close\n";
        };
        dc.onopen = function () {
            dataChannelLog.textContent += "- open\n";
        };
        dc.onmessage = function (evt) {
            dataChannelLog.textContent += "< " + evt.data + "\n";

            if (evt.data.substring(0, 4) === "pong") {
                var elapsed_ms =
                    current_stamp() - parseInt(evt.data.substring(5), 10);
                dataChannelLog.textContent += " RTT " + elapsed_ms + " ms\n";
            }
        };
    }

    negotiate();

    document.getElementById("stop").style.display = "inline-block";
}

function stop() {
    document.getElementById("stop").style.display = "none";

    // close data channel
    if (dc) {
        dc.close();
    }

    // close peer connection
    setTimeout(function () {
        pc.close();
    }, 500);
}

setInterval(async () => {
    if (!pc) {
        return;
    }

    const stats = await pc.getStats(null);

    let statsOutput = "";

    stats.forEach((report) => {
        statsOutput +=
            `<h2>Report: ${report.type}</h2>\n<strong>ID:</strong> ${report.id}<br>\n` +
            `<strong>Timestamp:</strong> ${report.timestamp}<br>\n`;

        // Now the statistics for this report; we intentionally drop the ones we
        // sorted to the top above

        Object.keys(report).forEach((statName) => {
            if (
                statName !== "id" &&
                statName !== "timestamp" &&
                statName !== "type"
            ) {
                statsOutput += `<strong>${statName}:</strong> ${report[statName]}<br>\n`;
            }
        });
    });

    statsLog.innerHTML = statsOutput;
}, 1000);

function switch_stream() {
    var message = "switch " + current_stamp();
    dataChannelLog.textContent += "> " + message + "\n";
    dc.send(message);
}

var time_start = null;

function current_stamp() {
    if (time_start === null) {
        time_start = new Date().getTime();
        return 0;
    } else {
        return new Date().getTime() - time_start;
    }
}
