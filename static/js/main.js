const display_message = (res) => {
  if(!res.message) {
    console.log("No Response")
    return
  }


  let main_message_container = document.querySelector('.message-container')
  let message = res.message
  let success = res.success

  let message_container = main_message_container.cloneNode(true)
  document.body.appendChild(message_container)

  let message_content = message_container.querySelector('.message-content')
  let message_loader = message_container.querySelector('.message-loader')

  success ? message_container.classList.add('successTrue'): message_container.classList.add('successFalse')

  message_content.textContent = message
  setTimeout(() => {message_container.classList.add('shown'); message_loader.classList.add('go')}, 400)
  setTimeout(() => {message_container.classList.remove('shown'); message_container.remove()}, 5000)
}

console.log("MAIN JS Loaded")
