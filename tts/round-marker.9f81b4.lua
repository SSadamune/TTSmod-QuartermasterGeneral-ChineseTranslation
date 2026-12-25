-- Quartermaster General: left round track on the locked map (42061c).
local trackX, boardY = -26.22, 2.126315
local firstZ, spacing, rounds = -12.615, 1.289, 20
local targetZ
local zero = {0, 0, 0}

local function align()
    self.setVelocity(zero)
    self.setAngularVelocity(zero)
    self.setRotation({0, 180, 0})
    self.setPosition({trackX, boardY, targetZ})
end

local function snap(z)
    local offset = math.floor((z - firstZ) / spacing + 0.5)
    offset = math.max(0, math.min(rounds - 1, offset))
    targetZ = firstZ + offset * spacing
    align()
end

function onLoad()
    snap(self.getPosition().z)
end

function onPickUp()
    targetZ = nil
end

function onDrop(color)
    -- The lifted piece can lag behind the hand on a quick drag.
    local player = color and Player[color]
    local pos = player and player.getPointerPosition() or self.getPosition()
    snap(pos.z)
end

-- Cancel residual throws or bumps, leaving the marker free to pick up again.
function onFixedUpdate()
    if not targetZ or self.resting or self.held_by_color then return end
    local p = self.getPosition()
    local r = self.getRotation()
    if math.abs(p.x - trackX) > 0.01 or math.abs(p.z - targetZ) > 0.01
        or math.abs(p.y - boardY) > 0.03 or math.abs(r.y - 180) > 0.5
        or math.min(r.x, 360 - r.x) > 0.5 or math.min(r.z, 360 - r.z) > 0.5 then
        align()
    end
end
