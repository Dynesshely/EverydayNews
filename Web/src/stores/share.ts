import { defineStore } from 'pinia'

export const useShareStore = defineStore('share', {
  state: () => ({
    visible: false,
    generating: false,
    objectUrl: '',
    filename: '',
    url: '',
    blob: null as Blob | null,
  }),
  actions: {
    setGenerating(value: boolean) {
      this.generating = value
    },
    open(blob: Blob, filename: string, url: string) {
      this.revoke()
      this.blob = blob
      this.objectUrl = URL.createObjectURL(blob)
      this.filename = filename
      this.url = url
      this.visible = true
    },
    close() {
      this.visible = false
      this.revoke()
    },
    revoke() {
      if (this.objectUrl) {
        URL.revokeObjectURL(this.objectUrl)
        this.objectUrl = ''
      }
      this.blob = null
    },
  },
})
