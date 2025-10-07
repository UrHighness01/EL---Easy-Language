# Discord Bot Example - EL Async/Await Demo
#
# This example demonstrates EL's async/await capabilities by creating
# a functional Discord bot. It showcases:
# - async def functions
# - await expressions
# - Event handling
# - Real-world async patterns
#
# Setup:
# 1. Install discord.py: pip install discord.py
# 2. Create a bot at https://discord.com/developers/applications
# 3. Get your bot token and replace YOUR_BOT_TOKEN below
# 4. Invite the bot to your server with appropriate permissions
#
# Run:
# el run examples/discord_bot.el

# Import Python's discord library via FFI
discord = py_import("discord")
asyncio = py_import("asyncio")

# Bot configuration
BOT_TOKEN = "YOUR_BOT_TOKEN"  # Replace with your actual token
COMMAND_PREFIX = "!"

# Create bot client with intents
intents = discord.Intents.default()
intents.message_content = true  # Required for reading message content
client = discord.Client(intents=intents)

# ============================================================================
# Event Handlers
# ============================================================================

async def on_ready():
    """Called when the bot successfully connects to Discord"""
    print("🤖 Bot is online!")
    print("Logged in as:", client.user.name)
    print("Bot ID:", client.user.id)
    print("Connected to", len(client.guilds), "server(s)")
    print("Ready to receive commands!")

async def on_message(message):
    """Called when a message is sent in any channel the bot can see"""

    # Ignore messages from the bot itself to prevent loops
    if message.author == client.user:
        return

    # Get message content
    content = message.content

    # ========================================================================
    # Command: !ping
    # ========================================================================
    if content == COMMAND_PREFIX + "ping":
        await message.channel.send("🏓 Pong!")
        return

    # ========================================================================
    # Command: !hello
    # ========================================================================
    if content == COMMAND_PREFIX + "hello":
        response = "👋 Hello, " + message.author.name + "!"
        await message.channel.send(response)
        return

    # ========================================================================
    # Command: !users
    # ========================================================================
    if content == COMMAND_PREFIX + "users":
        if message.guild:  # Make sure it's in a server, not DM
            count = len(message.guild.members)
            response = "👥 Total users in this server: " + str(count)
            await message.channel.send(response)
        else:
            await message.channel.send("❌ This command only works in servers!")
        return

    # ========================================================================
    # Command: !serverinfo
    # ========================================================================
    if content == COMMAND_PREFIX + "serverinfo":
        if message.guild:
            guild = message.guild

            # Create an embed for prettier display
            embed = discord.Embed(
                title="📊 Server Information",
                description=guild.name,
                color=0x3498db  # Blue color
            )

            # Add fields
            embed.add_field(name="Server ID", value=str(guild.id), inline=true)
            embed.add_field(name="Owner", value=str(guild.owner), inline=true)
            embed.add_field(name="Members", value=str(len(guild.members)), inline=true)
            embed.add_field(name="Channels", value=str(len(guild.channels)), inline=true)
            embed.add_field(name="Roles", value=str(len(guild.roles)), inline=true)
            embed.add_field(name="Created", value=guild.created_at.strftime("%Y-%m-%d"), inline=true)

            # Set server icon if available
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)

            await message.channel.send(embed=embed)
        else:
            await message.channel.send("❌ This command only works in servers!")
        return

    # ========================================================================
    # Command: !count <number>
    # Demonstrates async loops and gather()
    # ========================================================================
    if content.startswith(COMMAND_PREFIX + "count "):
        parts = content.split(" ")
        if len(parts) >= 2:
            try:
                # Get the number to count to
                n = int(parts[1])

                if n < 1 or n > 10:
                    await message.channel.send("❌ Please provide a number between 1 and 10")
                    return

                # Send initial message
                await message.channel.send("🔢 Counting to " + str(n) + "...")

                # Count with delays (demonstrates async)
                i = 1
                while i <= n:
                    await message.channel.send(str(i))
                    await asyncio.sleep(0.5)  # Wait 0.5 seconds between numbers
                    i = i + 1

                await message.channel.send("✅ Done counting!")

            except Exception as e:
                await message.channel.send("❌ Error: " + str(e))
        return

    # ========================================================================
    # Command: !multi <msg1> <msg2> <msg3>
    # Demonstrates concurrent operations with gather()
    # ========================================================================
    if content.startswith(COMMAND_PREFIX + "multi "):
        parts = content.split(" ")
        if len(parts) >= 2:
            # Get all message parts
            messages = parts[1:]  # Skip the command itself

            # Create coroutines for sending messages
            # Note: In practice you'd use a helper function, but showing inline for clarity
            await message.channel.send("📤 Sending " + str(len(messages)) + " messages concurrently...")

            # Send all messages (they'll appear almost simultaneously)
            tasks = []
            for msg in messages:
                tasks = tasks + [message.channel.send("📨 " + msg)]

            # Wait for all to complete using gather()
            # Note: gather() runs them concurrently, not sequentially
            await gather(*tasks)

            await message.channel.send("✅ All messages sent!")
        return

    # ========================================================================
    # Command: !help
    # ========================================================================
    if content == COMMAND_PREFIX + "help":
        help_text = """
📖 **Available Commands:**

`!ping` - Check if bot is responsive
`!hello` - Get a personalized greeting
`!users` - Show total user count in server
`!serverinfo` - Display detailed server information
`!count <n>` - Count from 1 to n (max 10)
`!multi <msg1> <msg2> ...` - Send multiple messages concurrently
`!help` - Show this help message

**Example:** `!count 5` or `!multi hello world foo`
        """
        await message.channel.send(help_text.strip())
        return

# ============================================================================
# Register event handlers
# ============================================================================

# Note: In discord.py, we use decorators, but EL doesn't have those yet
# So we manually register the event handlers
client.event(on_ready)
client.event(on_message)

# ============================================================================
# Main execution
# ============================================================================

print("🚀 Starting Discord bot...")
print("Use Ctrl+C to stop the bot")
print("")

try:
    # Run the bot (this is an async operation)
    # The bot will stay running until interrupted
    await client.start(BOT_TOKEN)
except Exception as e:
    print("❌ Error starting bot:", e)
    print("")
    print("💡 Troubleshooting:")
    print("1. Make sure you replaced YOUR_BOT_TOKEN with your actual bot token")
    print("2. Install discord.py: pip install discord.py")
    print("3. Check your bot has 'Message Content Intent' enabled in Discord Developer Portal")
    print("4. Ensure your bot is invited to a server")
