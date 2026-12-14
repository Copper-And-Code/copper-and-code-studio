# Bricks

A game: break all the bricks with the ball, without letting it fall. Drag a finger anywhere on the
screen to move the paddle, and lift it to launch the ball; in the simulator the mouse is the
finger. Where the ball hits the paddle decides its angle: the edges send it sideways. There are
three lives, and each cleared wall comes back faster. After the game over a touch starts again.

Open `project.json` and press F5.

What to look at: the page holds only the background, the score, the paddle, the ball and the
message, with a Timer and a Buzzer; the bricks are created in the general code, with one shared
style for each row. Every size is computed from the screen: the widths of the paddle and of the
bricks from its width, the others in units of 1/240 of its short side, so the same project plays
at other resolutions.

It was built by an AI agent from one sentence, through the MCP server. It was called Breakout
then, and was renamed afterwards.
