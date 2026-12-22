#include "stdafx.h"
#include "StageLevel.h"
#include "EnemyManager.h"
#include <cmath>
#include <cstdio>
#include <cwchar>
#include <string>

namespace
{
    const char* StageLevelPath = "Assets/level/StageLevel.tkl";

    // 名前が prefix で始まるか。
    bool StartsWith(const wchar_t* name, const wchar_t* prefix)
    {
        return wcsncmp(name, prefix, wcslen(prefix)) == 0;
    }
    // "EN_00_Mushroom_0" の "Mushroom" から敵の種類を決める。わからないときは false。
    bool ParseEnemyType(const std::wstring& text, EnemyType& type)
    {
        if (text == L"Mushroom") { type = EnemyType::Mushroom; return true; }
        if (text == L"GoblinArcher") { type = EnemyType::GoblinArcher; return true; }
        if (text == L"Bat") { type = EnemyType::Bat; return true; }
        if (text == L"Plant") { type = EnemyType::Plant; return true; }
        return false;
    }
    // 小物の部品があるか（Assets/modelData/Props/名前.tkm）。調べた結果は覚えておく。
    bool PropExists(const std::string& model)
    {
        static std::map<std::string, bool> cache;
        auto found = cache.find(model);
        if (found != cache.end()) return found->second;
        const std::string path = "Assets/modelData/Props/" + model + ".tkm";
        FILE* file = fopen(path.c_str(), "rb");
        if (file != nullptr) fclose(file);
        return cache[model] = (file != nullptr);
    }
    // ワイド文字の名前を、ふつうの文字列にする（部品の名前は英数字だけ）。
    std::string Narrow(const std::wstring& text)
    {
        std::string result;
        for (wchar_t c : text) result += (c < 128) ? static_cast<char>(c) : '_';
        return result;
    }

    // 箱の目印：位置が中心、拡大率×100 が半分の大きさ（Max の 200×200×200 の箱を拡大したもの）。
    StageLevel::Box ToBox(const LevelObjectData& data)
    {
        StageLevel::Box box;
        box.center = data.position;
        box.halfSize = Vector3(std::abs(data.scale.x), std::abs(data.scale.y), std::abs(data.scale.z)) * 100.0f;
        return box;
    }
}

bool StageLevel::Load(const char* filePath)
{
    // レベルを読む関数は、ファイルがないとエラーの窓を出して止まるので、先にあるか調べる。
    FILE* file = fopen(filePath, "rb");
    if (file == nullptr) return false;
    fclose(file);

    // K2のレベルの読み込み（LevelRender）。目印ごとにフック関数が呼ばれる。
    LevelRender level;
    level.Init(filePath, [&](LevelObjectData& data) {
        const wchar_t* name = data.name;
        int index = 0;
        wchar_t rest[128] = {};
        if (swscanf_s(name, L"RP_%d", &index) == 1)
        {
            returnPoints[index] = data.position;
        }
        else if (swscanf_s(name, L"CAM_%d_%127ls", &index, rest, 128) == 2)
        {
            if (rest[0] == L'S') cameraStarts[index] = data.position;
            else if (rest[0] == L'E') cameraEnds[index] = data.position;
        }
        else if (StartsWith(name, L"BA_") && swscanf_s(name, L"BA_%d", &index) == 1)
        {
            Battle& battle = battles[index];
            if (wcsstr(name, L"_GATE") != nullptr)
            {
                battle.hasGate = true;
                battle.gatePosition = data.position;
                battle.gateWidth = std::abs(data.scale.x) * 200.0f;
            }
            else
            {
                battle.hasArea = true;
                battle.area = ToBox(data);
            }
        }
        else if (swscanf_s(name, L"EN_%d_%127ls", &index, rest, 128) == 2)
        {
            // rest は "Mushroom_0"。最初の "_" までが種類。
            std::wstring text(rest);
            const size_t underscore = text.find(L'_');
            if (underscore != std::wstring::npos) text = text.substr(0, underscore);
            EnemyType type;
            if (ParseEnemyType(text, type)) battles[index].spawns.push_back({ data.position, type });
        }
        else if (swscanf_s(name, L"FALL_%d", &index) == 1)
        {
            fallZones[index] = ToBox(data);
        }
        else if (wcscmp(name, L"GOAL") == 0)
        {
            hasGoal = true;
            goal = data.position;
        }
        else if (swscanf_s(name, L"CB_%d", &index) == 1)
        {
            crumblingBlocks[index] = data.position;
        }
        else if (swscanf_s(name, L"ROCK_%d", &index) == 1)
        {
            fallingRocks[index] = data.position;
        }
        else if (swscanf_s(name, L"WIND_%d", &index) == 1)
        {
            winds[index] = ToBox(data);
        }
        else if (StartsWith(name, L"COL_"))
        {
            collisionBoxes.push_back({ std::string(), data.position, data.rotation, data.scale });
        }
        else
        {
            // 小物：「部品の名前#何でも」。# より前が部品の名前（# がなければ名前全体）。
            std::wstring text(name);
            const size_t sharp = text.find(L'#');
            if (sharp != std::wstring::npos) text = text.substr(0, sharp);
            const std::string model = Narrow(text);
            if (!model.empty() && PropExists(model))
                props.push_back({ model, data.position, data.rotation, data.scale });
        }
        // true を返すと、レベルの仕組みはこの目印のモデルを作らない（目印は見えない物なので、作らない）。
        return true;
    });
    m_isLoaded = true;
    return true;
}

StageLevel& GetStageLevel()
{
    static StageLevel level;
    static bool isTried = false;
    if (!isTried)
    {
        isTried = true;
        level.Load(StageLevelPath);
    }
    return level;
}
