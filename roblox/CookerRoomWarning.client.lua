-- Photosensitivity warning shown when a player joins, before they see the club.
-- Where it goes: StarterPlayer > StarterPlayerScripts > new LocalScript named CookerRoomWarning.
-- It uses the game's existing per-player settings: CR_ReduceFlash and CR_Strobe.
local Players = game:GetService("Players")
local GuiService = game:GetService("GuiService")
local player = Players.LocalPlayer

-- while the question is on screen, keep flashing reduced
player:SetAttribute("CR_ReduceFlash", true)

local gui = Instance.new("ScreenGui")
gui.Name, gui.IgnoreGuiInset, gui.DisplayOrder, gui.ResetOnSpawn = "CookerRoomWarning", true, 1000, false

local shade = Instance.new("Frame") -- solid, so nothing flashes behind the warning
shade.Size, shade.BackgroundColor3, shade.BorderSizePixel, shade.Active = UDim2.fromScale(1, 1), Color3.fromRGB(9, 9, 9), 0, true
shade.Parent = gui

local card = Instance.new("ScrollingFrame")
card.AnchorPoint, card.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
card.Size = UDim2.new(0.92, 0, 0.9, 0)
card.BackgroundColor3, card.BorderSizePixel, card.ScrollBarThickness = Color3.fromRGB(26, 16, 13), 0, 4
card.CanvasSize, card.AutomaticCanvasSize = UDim2.new(), Enum.AutomaticSize.Y
card.Parent = shade
local limit = Instance.new("UISizeConstraint") limit.MaxSize = Vector2.new(560, 470) limit.Parent = card
Instance.new("UICorner", card).CornerRadius = UDim.new(0, 12)
local pad = Instance.new("UIPadding")
pad.PaddingTop, pad.PaddingBottom, pad.PaddingLeft, pad.PaddingRight = UDim.new(0, 18), UDim.new(0, 18), UDim.new(0, 22), UDim.new(0, 22)
pad.Parent = card
local list = Instance.new("UIListLayout")
list.Padding, list.SortOrder, list.HorizontalAlignment = UDim.new(0, 12), Enum.SortOrder.LayoutOrder, Enum.HorizontalAlignment.Center
list.Parent = card

local function text(order, content, size, color, font)
	local label = Instance.new("TextLabel")
	label.LayoutOrder, label.Text, label.TextSize, label.TextColor3, label.Font = order, content, size, color, font
	label.BackgroundTransparency, label.TextWrapped = 1, true
	label.Size, label.AutomaticSize = UDim2.new(1, 0, 0, 0), Enum.AutomaticSize.Y
	label.Parent = card
end

local cream, amber = Color3.fromRGB(244, 230, 208), Color3.fromRGB(255, 176, 0)
text(1, "⚠ FLASHING LIGHTS", 24, amber, Enum.Font.Michroma)
text(2, "This club uses flashing lights and strobe effects. They can trigger seizures in people with photosensitive epilepsy. If you have had a seizure or are not sure, choose reduced flashing. Stop playing if you feel unwell.", 17, cream, Enum.Font.Gotham)
text(3, "Uwaga: migające światła i stroboskopy mogą wywołać napad padaczkowy u osób z nadwrażliwością na światło. Jeśli nie masz pewności, wybierz ograniczone błyski.", 15, Color3.fromRGB(181, 156, 141), Enum.Font.Gotham)

local function choose(reduced)
	gui:Destroy()
	GuiService.SelectedObject = nil
	local function apply()
		player:SetAttribute("CR_ReduceFlash", reduced)
		if reduced then player:SetAttribute("CR_Strobe", false) end
	end
	apply()
	if reduced then
		-- saved settings can arrive a moment after joining; do not let them undo this choice
		local connection = player:GetAttributeChangedSignal("CR_ReduceFlash"):Connect(function()
			if player:GetAttribute("CR_ReduceFlash") ~= true then apply() end
		end)
		task.delay(10, function() connection:Disconnect() end) -- after that, the Settings menu decides
	end
end

local function button(order, content, background, ink, reduced)
	local b = Instance.new("TextButton")
	b.LayoutOrder, b.Text, b.TextSize, b.Font, b.TextColor3, b.BackgroundColor3 = order, content, 18, Enum.Font.GothamBold, ink, background
	b.Size, b.BorderSizePixel, b.TextWrapped = UDim2.new(1, 0, 0, 50), 0, true
	Instance.new("UICorner", b).CornerRadius = UDim.new(0, 8)
	b.Activated:Connect(function() choose(reduced) end)
	b.Parent = card
	return b
end

local safe = button(4, "Enter with reduced flashing  /  Ogranicz błyski", Color3.fromRGB(255, 122, 20), Color3.fromRGB(22, 6, 3), true)
button(5, "Enter with all effects  /  Pełne efekty", Color3.fromRGB(58, 31, 24), cream, false)

gui.Parent = player:WaitForChild("PlayerGui")
if game:GetService("UserInputService").GamepadEnabled then GuiService.SelectedObject = safe end
