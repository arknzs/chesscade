import json
import random
from pathlib import Path

from pygame import error, mixer


class Soundtrack:
    def __init__(self, settings):
        self.settings=settings
        self.enabled=True
        self.volume=35
        try:
            data=json.loads(settings.read_text(encoding="utf8"))
            self.enabled=data["enabled"] is not False
            self.volume=max(0,min(100,int(data["volume"])))
        except (OSError,ValueError,KeyError,TypeError):
            pass
        directory=Path(__file__).resolve().parent
        if not (directory/"music").is_dir():
            directory=directory.parent
        else:
            directory=directory/"music"
        self.tracks=sorted(directory.glob("ambient*.wav"))
        self.raid_tracks={name:directory/f"{name}-ambient.wav" for name in ("pirates","knight")}
        self.raid_tracks["queen"]=directory/"queen-main-theme.wav"
        self.raid_name=None
        self.raid_sounds={}
        self.raid_channel=None
        self.queue=[]
        self.last=None
        self.available=False
        self.paused=False

    def configure(self,enabled,volume):
        self.enabled=enabled
        self.volume=volume
        if self.available:
            mixer.music.set_volume(volume/100 if enabled else 0)
            if self.raid_channel is not None:
                self.raid_channel.set_volume(volume/100 if enabled else 0)
        try:
            self.settings.parent.mkdir(parents=True,exist_ok=True)
            self.settings.write_text(json.dumps(dict(enabled=enabled,volume=volume)),encoding="utf8")
        except OSError:
            pass

    def next_track(self):
        if not self.queue:
            self.queue=self.tracks[:]
            random.shuffle(self.queue)
            if len(self.queue)>1 and self.queue[-1]==self.last:
                self.queue[-1],self.queue[0]=self.queue[0],self.queue[-1]
        return self.queue.pop()

    def tick(self,external=False,raid=None):
        if not self.available and not self.tracks and not (raid in self.raid_tracks):
            return
        if not self.available:
            try:
                mixer.init()
            except error:
                self.tracks=[]
                self.raid_tracks.clear()
                return
            self.available=True
        if self.raid_channel is not None and (raid!=self.raid_name or external):
            self.raid_channel.stop()
            self.raid_channel=None
        if external or (raid in self.raid_tracks):
            if not self.paused and mixer.music.get_busy():
                mixer.music.pause()
                self.paused=True
            if raid and not external and self.raid_channel is None:
                try:
                    if raid not in self.raid_sounds:
                        self.raid_sounds[raid]=mixer.Sound(str(self.raid_tracks[raid]))
                    channel=mixer.Channel(0)
                    channel.set_volume(self.volume/100 if self.enabled else 0)
                    channel.play(self.raid_sounds[raid],loops=-1)
                    self.raid_name=raid
                    self.raid_channel=channel
                except (error,OSError):
                    self.raid_tracks.pop(raid,None)
            return
        if self.paused:
            mixer.music.unpause()
            self.paused=False
        if not mixer.music.get_busy():
            for _ in range(len(self.tracks)):
                track=self.next_track()
                try:
                    mixer.music.load(str(track))
                    mixer.music.set_volume(self.volume/100 if self.enabled else 0)
                    mixer.music.play()
                    self.last=track
                    return
                except error:
                    continue
            self.tracks=[]

    def close(self):
        if self.available:
            mixer.quit()
