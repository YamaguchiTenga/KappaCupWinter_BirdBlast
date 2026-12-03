#pragma once
#include "Actor.h"

class Player;
class Stage;

class GoalItem : public Actor
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

    bool IsCollected() const { return m_isCollected; }

private:
    const Player* m_player = nullptr;
    const Stage* m_stage = nullptr;
    bool m_isCollected = false;
};
