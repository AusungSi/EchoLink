package com.ruoyi.system.service.impl;

import java.util.List;
import com.ruoyi.common.utils.DateUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.ruoyi.system.mapper.AnaPointMapper;
import com.ruoyi.system.domain.AnaPoint;
import com.ruoyi.system.service.IAnaPointService;

/**
 * 点Service业务层处理
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
@Service
public class AnaPointServiceImpl implements IAnaPointService 
{
    @Autowired
    private AnaPointMapper anaPointMapper;

    /**
     * 查询点
     * 
     * @param id 点主键
     * @return 点
     */
    @Override
    public AnaPoint selectAnaPointById(Long id)
    {
        return anaPointMapper.selectAnaPointById(id);
    }

    /**
     * 查询点列表
     * 
     * @param anaPoint 点
     * @return 点
     */
    @Override
    public List<AnaPoint> selectAnaPointList(AnaPoint anaPoint)
    {
        return anaPointMapper.selectAnaPointList(anaPoint);
    }

    /**
     * 新增点
     * 
     * @param anaPoint 点
     * @return 结果
     */
    @Override
    public int insertAnaPoint(AnaPoint anaPoint)
    {
        anaPoint.setCreateTime(DateUtils.getNowDate());
        return anaPointMapper.insertAnaPoint(anaPoint);
    }

    /**
     * 修改点
     * 
     * @param anaPoint 点
     * @return 结果
     */
    @Override
    public int updateAnaPoint(AnaPoint anaPoint)
    {
        anaPoint.setUpdateTime(DateUtils.getNowDate());
        return anaPointMapper.updateAnaPoint(anaPoint);
    }

    /**
     * 批量删除点
     * 
     * @param ids 需要删除的点主键
     * @return 结果
     */
    @Override
    public int deleteAnaPointByIds(Long[] ids)
    {
        return anaPointMapper.deleteAnaPointByIds(ids);
    }

    /**
     * 删除点信息
     * 
     * @param id 点主键
     * @return 结果
     */
    @Override
    public int deleteAnaPointById(Long id)
    {
        return anaPointMapper.deleteAnaPointById(id);
    }
}
