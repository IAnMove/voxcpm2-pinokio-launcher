module.exports = {
  run: [
    {
      when: "{{exists('app')}}",
      method: "fs.rm",
      params: {
        path: "app"
      }
    },
    {
      when: "{{exists('cache')}}",
      method: "fs.rm",
      params: {
        path: "cache"
      }
    }
  ]
}
